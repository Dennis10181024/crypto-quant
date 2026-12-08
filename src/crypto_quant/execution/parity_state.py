"""Validate Demo decisions using observed state without advancing a shadow account."""
from collections import Counter, defaultdict
import math
from types import SimpleNamespace

from ..config import BAR_MS, FUND_MS, SYMBOLS
from ..engine import Bar
from ..strategies.trend_strategies import T2_LO, TrendPolicy
from ..trend_engine import Campaign, EPS, Ledger, SLIPPAGE, eligible_targets
from .adapters import order_quantity
from .market import iso

DISCRETIONARY = frozenset(("entry", "resize_up", "resize_down", "signal_exit"))
FINAL_STATUS = frozenset(("filled", "partial", "blocked"))
RISK_EXITS = frozenset(("stop", "liquidation"))
OPERATIONAL_BLOCKS = frozenset(("marked_leverage_cap", "halt_new_entries", "utc_order_limit"))


def quantity_matches(a, b):
    return a is not None and b is not None and math.isclose(a, b, abs_tol=1e-9, rel_tol=1e-8)


def fill_side(row):
    return 1 if row["side"] == "buy" else -1


def ordered_fills(fills):
    return sorted(fills, key=lambda r: (r["fill_ms"], r["event_id"]))


def decision_expectations(frames, checkpoints, settled, market, stamps):
    policy = TrendPolicy(T2_LO, frames)
    closes = {r["ts_utc"]: r for r in checkpoints}
    marks = {s: market[s]["15m"].set_index("close_ms").mark_close.to_dict() for s in SYMBOLS}
    fills = ordered_fills(settled)
    exposure = Counter()
    raw_signals, actions, allowed = {}, {}, {}
    cursor = 0
    for stamp in sorted(stamps):
        while cursor < len(fills) and fills[cursor]["fill_ms"] <= stamp:
            row = fills[cursor]
            symbol = row["symbol"]
            exposure[symbol] += fill_side(row) * row["filled_qty"]
            native_stop = row["reason"] == "stop" and row["venue_ts_utc"] is not None and row["order_type"] == "STOP_MARKET"
            if row["reason"] in ("stop", "liquidation") and (exposure[symbol] <= EPS or native_stop):
                policy.stopped(symbol, 1)
            cursor += 1
        close = closes.get(stamp)
        if close is None:
            continue
        positions = {s: SimpleNamespace(side=1, qty=close[col], mark=marks[s].get(stamp, math.nan))
                     for s, col in zip(SYMBOLS, ("btc_qty", "eth_qty"), strict=True) if close[col] > EPS}
        raw = policy.targets(stamp, positions)
        accepted = eligible_targets(raw, positions, close["total_equity_usdt"], Counter())
        allowed[stamp] = accepted
        total = max(1., sum(abs(t.weight) for t in raw.values() if t.weight is not None))
        for symbol, target in raw.items():
            row = policy.rows[symbol][stamp]
            chosen = accepted.get(symbol)
            raw_signals[stamp, symbol] = (target.weight, row.score, row.vol, row.atr, row.funding)
            reason = ("unavailable" if target.weight is None else "deadband" if chosen and chosen.weight is None
                      else "flat_target" if target.weight == 0 else "eligible")
            actions[stamp, symbol] = (target.weight / total if target.weight is not None else None,
                                      int(bool(policy.cooldowns.get(symbol))), reason)
    return raw_signals, actions, allowed


def verify_order(rows, expected, specs):
    _, _, side, reason = expected[:4]
    qty, reference, mark, equity, held = expected[4:]
    if not rows or specs is None or qty is None or reference is None:
        return "missing order or venue spec evidence", None
    native, overlay, bid, ask = specs
    direction = 1 if side == "buy" else -1
    quote = (ask if direction == 1 else bid)
    if quote is None:
        quote = reference * (1 + direction * SLIPPAGE)
    notional_price = min(reference, quote)
    spec = order_quantity(qty, notional_price, native, overlay, reason == "signal_exit")
    for row in rows:
        measures = [(qty, row["continuous_target_qty"]), (spec.legal, row["venue_legal_qty"]),
                    (spec.submit, row["requested_qty"]), (reference, row["ref_open_price"]),
                    (notional_price, row["notional_reference_price"])]
        if mark is not None:
            measures += [(mark, row["sizing_mark_price"]), (equity, row["pre_order_equity_usdt"]),
                         (held, row["pre_order_pos_qty"])]
        if (not all(quantity_matches(a, b) for a, b in measures)
                or row["mainnet_would_reject"] != int(spec.mainnet_would_reject)
                or (mark is not None and (row["protective"] != int(reason == "signal_exit")
                                         or row["reduce_only"] != int(direction < 0)
                                         or not quantity_matches(row["filled_qty"], row["actual_filled_qty"])))
                or ("mainnet_rejection_reason" in row.keys() and row["mainnet_rejection_reason"] != spec.mainnet_rejection_reason)):
            return (f"{row['status']} quantities or filters differ (expected continuous={qty:.12g}, "
                    f"legal={spec.legal:.12g}, requested={spec.submit:.12g}, reject={spec.mainnet_would_reject})"), spec
    outcome = [r for r in rows if r["status"] in FINAL_STATUS]
    if len(outcome) != 1:
        return "order does not have exactly one resolved outcome", spec
    row = outcome[0]
    if row["status"] != "blocked" and (spec.submit <= EPS or not 0 < row["filled_qty"] <= spec.submit + 1e-8):
        return "filled quantity is outside the executable quantity", spec
    if row["status"] == "blocked" and row["filled_qty"] != 0.:
        return "blocked order reports a fill", spec
    return None, spec


def verify_sizing(states, accepted, orders, specs, constraints, observations, capital):
    by_leg = defaultdict(list)
    for r in orders:
        by_leg[r["ts_utc"], r["symbol"], r["side"], r["reason"]].append(r)
    opening_exits = defaultdict(set)
    for row in observations:
        if row["reason"] not in RISK_EXITS:
            continue
        phase = row["execution_phase"] if "execution_phase" in row.keys() else None
        if phase == "open":
            opening_exits[row["ts_utc"]].add(row["symbol"])
        elif phase == "venue_open":
            opening_exits[row["ts_utc"] + 1].add(row["symbol"])

    checked, failed = set(), set()
    diagnostics = []

    def check(key, qty, reference, mark=None, equity=None, held=None):
        checked.add(key)
        rows = by_leg.get(key, ())
        message, sized = verify_order(rows, (*key, qty, reference, mark, equity, held), specs.get(key[:2]))
        fills = [r for r in rows if r["status"] in ("filled", "partial")]
        if not message and not fills and sized.submit > EPS and not any(
                event["cause"] in OPERATIONAL_BLOCKS for event in constraints.get(key, ())):
            message = "executable adjustment was blocked without an engineering reason"
        if message:
            failed.add(key)
            diagnostics.append(f"{iso(key[0])} {key[1]} {key[2]} {key[3]} {message}")
        return fills[0] if len(fills) == 1 and not message else None

    missing_states = sorted(set(accepted) - states.keys())
    for stamp, context in sorted(states.items()):
        boundary = stamp + 1
        desired = accepted.get(stamp, {})
        expected_symbols = desired.keys() - opening_exits[boundary]
        if set(context["target_symbols"]) != expected_symbols:
            diagnostics.append(f"{iso(stamp)} sizing targets disagree with the eligible actions and opening risk fills")
        targets = {s: desired[s] for s in context["target_symbols"] if s in desired}
        bars = {s: Bar(ref, ref, ref, ref, mark, mark, mark, mark, 0., tradeable, math.nan)
                for s, (ref, mark, tradeable) in context["bars"].items()}

        class StepLedger(Ledger):
            fill = None

            def transact(self, qty, ref, direction, idx, discretionary):
                fill_price, fee = self.fill["fill_price"], self.fill["fee_usdt"]
                slip = direction * (fill_price - ref) * qty
                self.cash -= fee + slip
                return fill_price, fee, slip

            def add(self, symbol, side, quantity, bar, target, idx):
                held = self.pos[symbol].qty if symbol in self.pos else 0.
                key = (boundary, symbol, "buy", "resize_up" if symbol in self.pos else "entry")
                self.fill = check(key, quantity, bar.open, bar.mark_open, self.equity(), held)
                if self.fill is not None:
                    super().add(symbol, side, self.fill["filled_qty"], bar, target, idx)

            def reduce(self, p, qty, ref, idx, reason, phase, discretionary=False):
                self.fill = check((boundary, p.symbol, "sell", reason), qty, ref, p.mark, self.equity(), p.qty)
                if self.fill is not None:
                    executed = self.fill["filled_qty"]
                    super().reduce(p, p.qty if abs(executed - p.qty) <= EPS else executed, ref, idx, reason, phase)

        ledger = StepLedger(capital, SLIPPAGE, .005, [boundary])
        ledger.cash = context["cash"]
        ledger.pos = {s: Campaign(**{**p, "opened": 0}) for s, p in context["positions"].items()}
        try:
            ledger.apply_targets(targets, bars, 0)
        except (AssertionError, ArithmeticError, ValueError, TypeError) as exc:
            diagnostics.append(f"{iso(stamp)} sizing from recorded state failed ({type(exc).__name__})")

    for key in sorted(by_leg.keys() - checked):
        if key[0] - 1 in states:
            checked.add(key)
            failed.add(key)
            diagnostics.append(f"{iso(key[0])} {key[1]} {key[3]} order absent from the single-step sizing replay")
        else:
            original = by_leg[key][0]
            if "notional_reference_price" in original.keys() and original["notional_reference_price"] is not None and key[:2] in specs:
                check(key, original["continuous_target_qty"], original["ref_open_price"])
    samples = len(checked)
    score = (100. * (1 - len(failed) / samples)) if samples else None
    return score, samples, diagnostics, len(missing_states)


def audit_closed_equity(closes, settled, funding, market, capital, start, end):
    """Rebuild measured equity from Demo cash movements and the closed marks."""
    issues = [f"{iso(r['fill_ms'])} {r['symbol']} missing booked fill price or fee" for r in settled
              if r["fill_price"] is None or r["fee_usdt"] is None]
    if issues:
        return issues
    fills = ordered_fills(settled)
    marks = {s: market[s]["15m"].set_index("close_ms").mark_close.to_dict() for s in SYMBOLS}
    fund_times = sorted(set(range((start + FUND_MS - 1) // FUND_MS * FUND_MS, end, FUND_MS)) | {ts for ts, _ in funding})
    prices = {s: col for s, col in zip(SYMBOLS, ("btc_qty", "eth_qty"), strict=True)}
    cash, exposure = capital, Counter()
    cursor = settlement = 0
    def transact(row):
        nonlocal cash
        qty = fill_side(row) * row["filled_qty"]
        cash -= qty * row["fill_price"] + row["fee_usdt"]
        exposure[row["symbol"]] += qty

    for close in closes:
        ts = close["ts_utc"]
        while settlement < len(fund_times) and fund_times[settlement] <= ts:
            settle = fund_times[settlement]
            while cursor < len(fills) and fills[cursor]["fill_ms"] < settle:
                transact(fills[cursor])
                cursor += 1
            for symbol in SYMBOLS:
                flow = funding.get((settle, symbol))
                if (exposure[symbol] > EPS) != (flow is not None):
                    issues.append(f"{iso(settle)} {symbol} funding event coverage differs from Demo exposure")
                cash += flow or 0.
            settlement += 1
        while cursor < len(fills) and fills[cursor]["fill_ms"] <= ts:
            transact(fills[cursor])
            cursor += 1
        if any(not quantity_matches(close[col], exposure[s]) for s, col in prices.items()):
            issues.append(f"{iso(ts)} closed position differs from Demo fills")
        expected = cash + sum(qty * marks[s].get(ts, math.nan) for s, qty in exposure.items() if abs(qty) > EPS)
        residual = close["total_equity_usdt"] - expected
        if not math.isfinite(residual) or abs(residual) > .01:
            issues.append(f"{iso(ts)} unattributed Demo equity {residual:.8f} USDT")
    return issues
