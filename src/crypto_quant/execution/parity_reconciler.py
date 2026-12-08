"""Compare the durable Demo journal with independent frozen-engine replay."""
from bisect import bisect_right
from collections import Counter, defaultdict
from contextlib import closing
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from tabulate import tabulate

from ..config import BAR_MS, FUND_MS, ROOT, SYMBOLS, load_settings
from ..data_collector import atomic_bytes
from ..engine import Tape
from ..oos_replay import RecordingPolicy, scoped, seed_tape
from ..strategies.trend_strategies import T2_LO, TrendPolicy, four_hour_features
from .. import trend_engine
from .adapters import common_increment, order_quantity, round_step
from .ledger_db import has_table, read_only, warmup_segments
from .live_runner import MAX_ORDERS, verify_frozen
from .market import FOUR_HOURS, BinancePublic, Rules, boundary_for, iso, now_ms
from .parity_state import audit_closed_equity, decision_expectations, quantity_matches, verify_sizing

OUT = ROOT / "artifacts" / "demo" / "parity_report.md"
REQUIRED_NATIVE_STOPS = 5
PRIVATE_DEMO = frozenset(("binance-demo", "bybit-demo"))


def market_window(feed, anchor, start, end, *, segments=None):
    segments = segments or [(start, anchor)]
    earliest = min(a for _, a in segments)
    fitted = feed.warm(earliest, end // FOUR_HOURS * FOUR_HOURS, end - 1)
    closed = feed.closed(start, end)
    market, frames = {}, {}
    expected = np.arange(start, end, BAR_MS)
    for symbol in SYMBOLS:
        if not np.array_equal(closed[symbol].open_ms, expected):
            raise ValueError("Shadow 15m input does not cover the entire measured window")
        four = fitted[symbol]["four"]
        if not np.array_equal(four.open_ms, np.arange(earliest, end // FOUR_HOURS * FOUR_HOURS, FOUR_HOURS)):
            raise ValueError("Shadow warm-up and measured 4h interval are incomplete")
        rates = fitted[symbol]["funding"]
        windows = []
        for i, (effective, seed) in enumerate(segments):
            until = segments[i + 1][0] if i + 1 < len(segments) else end
            subset = four_hour_features(four.loc[four.open_ms >= seed], rates)
            windows.append(subset.loc[subset.close_ms.between(effective - 1, until - 2)])
        frames[symbol] = pd.concat(windows, ignore_index=True)
        market[symbol] = {"15m": closed[symbol], "funding": rates}
    return market, frames, fitted


def trace_shadow(market, frames, start, end, capital, slippage, specs=None):
    cfg = load_settings()
    tape = Tape(market, cfg)
    actual = []
    spec_orders = {}
    day_orders = Counter()
    # Rule snapshots come from the journal. Order quantities are generated independently
    # by the frozen ledger, with the venue filter applied before each simulated fill.
    timelines = {} if specs is None else {s: ([x[0] for x in rows], rows) for s, rows in specs.items()}

    def rules_at(symbol, at):
        times, rows = timelines.get(symbol, ((), ()))
        index = bisect_right(times, at) - 1
        return rows[index][1:] if index >= 0 else (None, None, None, None)

    class Scope:
        def __init__(self):
            self.start_ms = start

        def check(self, values):
            if len(values) and (min(values) < start or max(values) >= end):
                raise ValueError("Shadow input outside the journal replay window")

    seeded = seed_tape(tape, Scope())
    seeded.times = np.r_[seeded.times, end]
    seeded.closes = np.r_[seeded.closes, end + BAR_MS - 1]
    for symbol, fields in seeded.fields.items():
        close, mark = fields[3][-1], fields[7][-1]
        if not np.isfinite([close, mark]).all():
            raise ValueError("Terminal shadow mark is missing")
        seeded.fields[symbol] = tuple(np.r_[column, value] for column, value in zip(
            fields, (close, close, close, close, mark, mark, mark, mark, 0., True, np.nan), strict=True))
    raw_signals = {}

    class ShadowPolicy(RecordingPolicy):
        def targets(self, now, positions):
            targets = super().targets(now, positions)
            for symbol, target in targets.items():
                row = self.policy.rows[symbol][now]
                raw_signals[now, symbol] = (target.weight, row.score, row.vol, row.atr, row.funding)
            return targets

    policy = ShadowPolicy(TrendPolicy(T2_LO, {s: table[table.close_ms < end - 1] for s, table in frames.items()}))
    flows = {}
    bar_ms = start - BAR_MS
    tape_bar = seeded.get

    def record_bar(symbol, idx):
        nonlocal bar_ms
        bar_ms = int(seeded.times[idx])
        return tape_bar(symbol, idx)

    seeded.get = record_bar

    class TracedLedger(trend_engine.Ledger):
        def size(self, symbol, side, qty, ref, idx, reason, protective):
            at = int(self.times[idx])
            native, overlay, bid, ask = rules_at(symbol, at)
            if native is None or reason == "end_of_development":
                return qty
            quote = ask if side > 0 else bid
            notional_price = min(ref, quote if quote is not None else ref * (1 + side * slippage))
            sized = order_quantity(qty, notional_price, native, overlay, protective)
            key = (at, symbol, "buy" if side > 0 else "sell", reason)
            day = at // 86_400_000
            executable = sized.submit if protective or day_orders[day] < MAX_ORDERS else 0.
            if executable and not protective:
                day_orders[day] += 1
            spec_orders[key] = (sized.legal, sized.mainnet_would_reject)
            return executable

        def round_stop(self, position, idx):
            native, overlay, _, _ = rules_at(position.symbol, int(self.times[idx]))
            if native and position.stop is not None:
                tick = common_increment(native.tick, overlay.tick) if overlay else native.tick
                position.stop = round_step(position.stop, tick, up=True)

        def open_risk(self, position, bar, idx):
            exit_reason = super().open_risk(position, bar, idx)
            if not exit_reason:
                self.round_stop(position, idx)
            return exit_reason

        def add(self, symbol, side, quantity, bar, target, idx):
            p = self.pos.get(symbol)
            reason = "entry" if p is None else "resize_up"
            quantity = self.size(symbol, side, quantity, bar.open, idx, reason, False)
            if not quantity:
                return
            record = (0, 0) if p is None else (p.fees, p.slippage)
            super().add(symbol, side, quantity, bar, target, idx)
            held = self.pos[symbol]
            self.round_stop(held, idx)
            actual.append((int(self.times[idx]), symbol, "buy", reason,
                           quantity, held.fees - record[0], held.slippage - record[1]))

        def reduce(self, p, qty, ref, idx, reason, phase, discretionary=False):
            protective = reason in ("stop", "liquidation", "leverage_exit", "signal_exit")
            qty = self.size(p.symbol, -p.side, qty, ref, idx, reason, protective)
            if not qty:
                return
            if math.isclose(qty, p.qty, rel_tol=0, abs_tol=trend_engine.EPS):
                qty = p.qty
            fee, slip = p.fees, p.slippage
            super().reduce(p, qty, ref, idx, reason, phase, discretionary)
            actual.append((int(self.times[idx]), p.symbol, "sell", reason, qty, p.fees - fee, p.slippage - slip))

        def apply_funding(self, position, rate):
            previous = position.funding
            super().apply_funding(position, rate)
            if start <= bar_ms < end and bar_ms % FUND_MS == 0:
                flows[bar_ms, position.symbol] = position.funding - previous

    def guard(values):
        if min(values) < start - BAR_MS or max(values) >= end + BAR_MS:
            raise ValueError("Shadow clock outside boundaries")

    run = scoped(trend_engine.simulate_targets, guard_timestamps=guard, Ledger=TracedLedger,
                 eligible_targets=policy.eligible)(seeded, policy, capital, slippage, cfg.maintenance_margin)
    events = [row for row in actual if start <= row[0] < end]
    signals = {}
    for ts, targets in policy.recorded.items():
        for symbol, target in targets.items():
            row = policy.policy.rows[symbol][ts]
            signals[ts, symbol] = (target.weight, row.score, row.vol, row.atr, row.funding)
    return {"events": events, "signals": signals, "raw_signals": raw_signals, "equity": float(run.equity[-2]),
            "gross_equity": float(run.gross_equity[-2]), "funding": sum(flows.values()), "funding_events": flows,
            "spec_orders": spec_orders}


def matching_constraint(live, shadow, constraints):
    if len(shadow) != 1 or len(live) > 1:
        return None
    for item in constraints:
        if (item["cause"] in ("venue_step", "venue_notional")
                and math.isclose(shadow[0], item["requested_qty"], abs_tol=1e-9, rel_tol=1e-6)
                and ((not live and item["allowed_qty"] == 0.) or (live and math.isclose(
                    live[0], item["allowed_qty"], abs_tol=1e-9, rel_tol=1e-6)))):
            return item["cause"]
    return None


def execution_attribution(fills, funding, close, market, shadow, capital, *, demo_opening_equity=None):
    live_costs, model_costs = defaultdict(lambda: [0., 0.]), defaultdict(lambda: [0., 0.])
    reference_cash = 0.
    net_quantity = Counter()
    complete = True
    for row in fills:
        qty, ref, price = row["filled_qty"], row["ref_open_price"], row["fill_price"]
        if row["fee_usdt"] is None or ref is None or price is None:
            complete = False
            continue
        side = 1 if row["side"] == "buy" else -1
        key = (row["execution_ms"] // BAR_MS * BAR_MS, row["symbol"], row["side"], row["reason"])
        costs = live_costs[key]
        costs[0] += row["fee_usdt"]
        costs[1] += (price - ref) * qty * side
        reference_cash -= side * ref * qty
        net_quantity[row["symbol"]] += side * qty
    for at, symbol, side, reason, _, fee, slip in shadow["events"]:
        costs = model_costs[at, symbol, side, reason]
        costs[0] += fee
        costs[1] += slip
    order_deltas = []
    for key in sorted(set(live_costs) | set(model_costs)):
        fee, slip = (a - b for a, b in zip(live_costs[key], model_costs[key]))
        if abs(fee) > 1e-9 or abs(slip) > 1e-9:
            order_deltas.append((iso(key[0]), *key[1:], fee, slip))
    model_funding = shadow["funding_events"]
    funding_deltas = []
    for at, symbol in sorted(set(funding) | set(model_funding)):
        a, b = funding.get((at, symbol)), model_funding.get((at, symbol))
        if a is None or b is None or not math.isclose(a, b, rel_tol=0, abs_tol=1e-9):
            funding_deltas.append((iso(at), symbol, a, b, (a or 0.) - (b or 0.)))
    reference_pnl = reference_cash
    for symbol, field in zip(SYMBOLS, ("btc_qty", "eth_qty"), strict=True):
        qty = close[field]
        complete &= math.isclose(qty, net_quantity[symbol], rel_tol=0, abs_tol=1e-8)
        reference_pnl += qty * market[symbol]["15m"].iloc[-1].mark_close
    demo_fee, demo_slip = (sum(values[i] for values in live_costs.values()) for i in (0, 1))
    model_fee, model_slip = (sum(values[i] for values in model_costs.values()) for i in (0, 1))
    equity = close["total_equity_usdt"] - shadow["equity"]
    fee_delta, slip_delta = demo_fee - model_fee, demo_slip - model_slip
    funding_delta = sum(funding.values()) - shadow["funding"]
    reference_delta = reference_pnl - (shadow["gross_equity"] - capital)
    opening = capital if demo_opening_equity is None else demo_opening_equity
    residual = close["total_equity_usdt"] - (opening + reference_pnl + sum(funding.values()) - demo_fee - demo_slip)
    return {"equity_delta_usdt": equity, "starting_equity_delta_usdt": opening - capital,
            "fee_delta_usdt": fee_delta, "funding_delta_usdt": funding_delta,
            "execution_slippage_delta_usdt": slip_delta, "reference_pnl_delta_usdt": reference_delta,
            "unattributed_equity_delta_usdt": residual, "unattributed_demo_equity_delta_usdt": residual,
            "reconciled": bool(complete and abs(residual) <= 0.01),
            "order_deltas": order_deltas, "funding_deltas": funding_deltas}


def signal_diffs(demo, shadow, required):
    keys = demo.keys() | shadow.keys() | required
    differences, timestamps = [], set()
    for ts, symbol in sorted(keys):
        a, b = demo.get((ts, symbol)), shadow.get((ts, symbol))
        if a is None or b is None or not np.allclose(
                [np.nan if v is None else v for v in a], [np.nan if v is None else v for v in b],
                equal_nan=True, rtol=0, atol=1e-10):
            differences.append(f"{iso(ts)} {symbol} target demo={a} shadow={b}")
            timestamps.add(ts)
    total = len({ts for ts, _ in keys})
    return differences, (100.0 * (1 - len(timestamps) / total) if total else None), total, len(keys)


def compare(path, feed=None, *, now=None):
    check = verify_frozen()
    checked_at = now_ms() if now is None else now
    with closing(read_only(path)) as conn:
        meta = conn.execute("SELECT * FROM account_meta").fetchone()
        if meta is None or meta["frozen_code_sha256"] != check:
            raise ValueError("Demo journal does not match the frozen strategy")
        start, run_id = meta["started_utc"], meta["run_id"]
        closes = conn.execute("SELECT * FROM equity_snapshots WHERE run_id=? AND ts_utc>=? AND ts_utc % ? = ? "
                              "ORDER BY ts_utc", (run_id, start, BAR_MS, BAR_MS - 1)).fetchall()
        if not closes:
            return {"gate": "INSUFFICIENT", "run_id": run_id, "adapter": meta["adapter"],
                    "checked_at": checked_at,
                    "live_readiness_gate": "INSUFFICIENT", "native_stop_samples": 0,
                    "required_native_stop_samples": REQUIRED_NATIVE_STOPS,
                    "why": "No completed post-start heartbeat is available."}
        end = closes[-1]["ts_utc"] + 1
        segments = [(ts, anchor) for ts, anchor in warmup_segments(conn, meta) if ts < end]
        uncovered = max(0, (boundary_for(checked_at) - end) // BAR_MS) + (end - start) // BAR_MS - len(closes)
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(orders_and_fills)")}
        telemetry = "stop_trigger_price" in columns
        stop_clock = "trigger_time_utc, venue_ts_utc" if telemetry else "venue_ts_utc"
        observations = conn.execute(f"SELECT *, rowid AS event_id, CASE WHEN reason='stop' THEN COALESCE({stop_clock}, ts_utc) "
                                    "ELSE ts_utc END AS execution_ms, COALESCE(venue_ts_utc, ts_utc) AS fill_ms "
                                    "FROM orders_and_fills WHERE run_id=? AND ((execution_ms>=? AND execution_ms<?) "
                                    "OR (fill_ms>=? AND fill_ms<?)) AND status IN ('filled','partial') "
                                    "ORDER BY execution_ms, rowid", (run_id, start, end, start, end)).fetchall()
        observed = [r for r in observations if start <= r["execution_ms"] < end]
        settled = [r for r in observations if start <= r["fill_ms"] < end]
        stored = conn.execute("SELECT * FROM signal_snapshots WHERE run_id=? AND timestamp_4h_utc>=? "
                              "AND timestamp_4h_utc<?", (run_id, start - 1, end - 1)).fetchall()
        initial = conn.execute("SELECT * FROM equity_snapshots WHERE run_id=? AND ts_utc=?", (run_id, start - 1)).fetchone()
        decision_states = {} if not has_table(conn, "decision_state") else {
            r["timestamp_4h_utc"]: json.loads(r["payload"]) for r in conn.execute(
                "SELECT * FROM decision_state WHERE run_id=? AND timestamp_4h_utc>=? AND timestamp_4h_utc<?",
                (run_id, start - 1, end - 1))}
        funding_events = {(r["settlement_utc"], r["symbol"]):r["cashflow_usdt"] for r in conn.execute(
            "SELECT * FROM funding_events WHERE run_id=? AND settlement_utc>=? AND settlement_utc<?", (run_id, start, end))}
        protection = [row[f"active_{coin}_stop"] is not None for row in conn.execute(
            "SELECT * FROM equity_snapshots WHERE run_id=? AND ts_utc>=? AND ts_utc<? AND ts_utc % ? = 0",
            (run_id, start, end, BAR_MS)) for coin in ("btc", "eth") if row[f"{coin}_qty"] > trend_engine.EPS]
        specs, step_specs = defaultdict(list), {}
        if has_table(conn, "execution_specs"):
            for r in conn.execute("SELECT * FROM execution_specs WHERE ts_utc>=? AND ts_utc<? ORDER BY ts_utc", (start, end)):
                native = Rules(**json.loads(r["native"]))
                overlay = Rules(**json.loads(r["mainnet"])) if r["mainnet"] is not None else None
                step_specs[r["ts_utc"], r["symbol"]] = native, overlay, r["bid"], r["ask"]
                specs[r["symbol"]].append((r["ts_utc"], *step_specs[r["ts_utc"], r["symbol"]]))
        orders = conn.execute("SELECT * FROM orders_and_fills WHERE run_id=? AND ts_utc>=? AND ts_utc<? "
                              "AND reason IN ('entry','resize_up','resize_down','signal_exit') AND "
                              "status IN ('intent','blocked','filled','partial') ORDER BY rowid", (run_id, start, end)).fetchall()
        audit = conn.execute("SELECT category,detail FROM audit WHERE ts_utc>=? AND ts_utc<? AND "
                             "category IN ('HALT_NEW_ENTRIES','api_error','late_decision','operator_resume') ORDER BY ts_utc",
                             (start, end)).fetchall()
        constraints = defaultdict(list)
        for row in conn.execute("SELECT ts_utc,detail FROM audit WHERE ts_utc>=? AND ts_utc<? AND "
                                "category='order_constraint'", (start, end)):
            item = json.loads(row["detail"])
            constraints[row["ts_utc"], item["symbol"], item["side"], item["reason"]].append(item)
        cached = {(row["symbol"], row["open_ms"]): json.loads(row["payload"]) for row in conn.execute(
            "SELECT symbol,open_ms,payload FROM candles WHERE interval='15m' AND open_ms>=? AND open_ms<?",
            (start, end))}
        previous_four = {(row["symbol"], row["open_ms"]): json.loads(row["payload"]) for row in conn.execute(
            "SELECT symbol,open_ms,payload FROM candles WHERE interval='4h' AND open_ms>=? AND open_ms<?",
            (min(a for _, a in segments), end - FOUR_HOURS + 1))}
        previous_funding = {(row["symbol"], row["source_ms"]): json.loads(row["payload"]) for row in conn.execute(
            "SELECT symbol,source_ms,payload FROM funding_source WHERE source_ms<?", (end,))}
    feed = feed or BinancePublic()
    market, frames, fitted = market_window(feed, meta["warmup_start"], start, end, segments=segments)
    feed_differences = []
    for symbol, inputs in market.items():
        for candle in inputs["15m"].itertuples():
            old = cached.get((symbol, candle.open_ms))
            if old is None or any(old[name] != getattr(candle, name) for name in (
                "open", "high", "low", "close", "mark_open", "mark_high", "mark_low", "mark_close")
                if not (old[name] is None and np.isnan(getattr(candle, name)))):
                feed_differences.append(f"{iso(candle.open_ms)} {symbol} candle source discrepancy")
        for row in fitted[symbol]["four"].itertuples():
            before = previous_four.get((symbol, row.open_ms))
            if before is None or any(before[key] != getattr(row, key) for key in ("open", "high", "low", "close")):
                feed_differences.append(f"{iso(row.open_ms)} {symbol} 4h source discrepancy")
        reference = {int(row.source_ms): row for row in fitted[symbol]["funding"].itertuples()}
        for (coin, ts), item in previous_funding.items():
            matched = reference.get(ts)
            if coin == symbol and (matched is None or item["funding_rate"] != matched.funding_rate
                                  or item["settlement_ms"] != matched.settlement_ms):
                feed_differences.append(f"{iso(ts)} {symbol} funding source discrepancy")
    feeds = 0 if not feed_differences else len(feed_differences)
    shadow = trace_shadow(market, frames, start, end, meta["initial_capital_usdt"], 0.0010, specs)
    priced = [r for r in settled if r["realized_slippage_bps"] is not None and r["fill_price"] is not None]
    realized = float(np.average([o["realized_slippage_bps"] for o in priced],
                      weights=[o["fill_price"] * o["filled_qty"] for o in priced])) if priced else None
    stressed = (trace_shadow(market, frames, start, end, meta["initial_capital_usdt"], max(0., realized) / 10_000, specs)
                if realized is not None else shadow)
    raw_signals = {(r["timestamp_4h_utc"], r["symbol"]):
                   (r["raw_target_w"], r["score_S"], r["vol_ann"], r["atr24"], r["fr_72h_ann"]) for r in stored}
    expected_symbols = {(ts - 1, symbol) for ts in range((start + FOUR_HOURS - 1) // FOUR_HOURS * FOUR_HOURS,
                        end, FOUR_HOURS) for symbol in SYMBOLS}
    stamps = {ts for ts, _ in expected_symbols}
    local_raw, local_actions, accepted = decision_expectations(frames, ([initial] if initial else []) + closes,
                                                               settled, market, stamps)
    missing_signal, score, clock_count, signal_count = signal_diffs(raw_signals, local_raw, expected_symbols)
    actual_actions = {(r["timestamp_4h_utc"], r["symbol"]): (r["capped_target_w"], r["cooldown_active"], r["action_reason"])
                      for r in stored}
    action_trace = {(r["timestamp_4h_utc"], r["symbol"]):
                    ((None if r["action_reason"] in ("deadband", "unavailable") else r["capped_target_w"]),
                     r["score_S"], r["vol_ann"], r["atr24"], r["fr_72h_ann"]) for r in stored}
    shadow_actions, _, _, _ = signal_diffs(action_trace, shadow["signals"], expected_symbols)
    action_keys = actual_actions.keys() | local_actions.keys() | expected_symbols
    missing_actions, action_times = [], set()
    for ts, symbol in sorted(action_keys):
        live, expected = actual_actions.get((ts, symbol)), local_actions.get((ts, symbol))
        if live is None or expected is None or live[1:] != expected[1:] or not (
                live[0] is None and expected[0] is None or quantity_matches(live[0], expected[0])):
            missing_actions.append(f"{iso(ts)} {symbol} action demo={live} expected={expected}")
            action_times.add(ts)
    action_count = len({ts for ts, _ in action_keys})
    action_score = 100. * (1 - len(action_times) / action_count) if action_count else None
    live_groups, replay_groups = defaultdict(list), defaultdict(list)
    for row in observed:
        at = row["execution_ms"]
        key = (at // BAR_MS * BAR_MS, row["symbol"], row["side"], row["reason"])
        live_groups[key].append(row["filled_qty"])
    for at, symbol, side, reason, qty, _, _ in shadow["events"]:
        replay_groups[at, symbol, side, reason].append(qty)
    keys = set(live_groups) | set(replay_groups)
    missed_stops = sum(max(0, len(replay_groups[k]) - len(live_groups[k])) for k in keys if k[-1] == "stop")
    differences, explained, bad_keys = [], [], set()
    for k in sorted(keys):
        live_qty, ref_qty = sorted(live_groups[k]), sorted(replay_groups[k])
        if len(live_qty) != len(ref_qty) or not np.allclose(live_qty, ref_qty, atol=1e-9, rtol=1e-6):
            discrepancy = f"{iso(k[0])} {k[1]} {k[2]} {k[3]} demo={live_qty} shadow={ref_qty}"
            known = specs.get(k[1], [])
            constraint = matching_constraint(live_qty, ref_qty, constraints[k]) if not known or k[0] < known[0][0] else None
            if constraint:
                explained.append(discrepancy + f" ({constraint})")
            else:
                differences.append(discrepancy)
            bad_keys.add(k)
    pair_score = 100.0 * (1 - len(missing_signal) / signal_count) if signal_count else None
    order_score = 100.0 * (1 - len(bad_keys) / len(keys)) if keys else None
    stop_keys = {k for k in keys if k[-1] == "stop"}
    stop_score = 100.0 * (1 - len(bad_keys & stop_keys) / len(stop_keys)) if stop_keys else None
    capital = meta["initial_capital_usdt"]
    spec_score, spec_samples, spec_diffs, missing_states = verify_sizing(decision_states, accepted, orders, step_specs,
                                                                         constraints, observations, capital)
    funding = sum(funding_events.values())
    demo_fees = sum(r["fee_usdt"] or 0.0 for r in settled)
    shadow_fees = sum(t[5] for t in shadow["events"])
    stop_fills = [r for r in settled if telemetry and r["reason"] == "stop" and r["stop_slippage_bps"] is not None]
    stop_slips = [r["stop_slippage_bps"] for r in stop_fills]
    median_slip = float(np.median(stop_slips)) if stop_slips else None
    native_samples = len({r["client_order_id"] for r in stop_fills if meta["adapter"] in PRIVATE_DEMO
                          and r["order_type"] == "STOP_MARKET" and r["venue_ts_utc"] is not None})
    protection_pct = 100.0 * sum(protection) / len(protection) if protection else None
    demo_opening = initial["total_equity_usdt"] if initial is not None else capital
    attribution = execution_attribution(settled, funding_events, closes[-1], market, shadow, capital,
                                        demo_opening_equity=demo_opening)
    equity_issues = audit_closed_equity(closes, settled, funding_events, market, demo_opening, start, end)
    if initial is None or demo_opening <= 0 or initial["btc_qty"] or initial["eth_qty"]:
        equity_issues.append("Missing valid flat opening equity snapshot for Demo")
    attribution["reconciled"] &= not equity_issues
    strict_failure = (missing_signal or missing_actions or spec_diffs or equity_issues or not attribution["reconciled"]
                      or feeds or uncovered or False in protection or realized is not None and realized > 15.)
    gate = ("FAIL" if strict_failure else "PASS" if score == action_score == spec_score == 100. and not missing_states
            and stop_fills and realized is not None and protection_pct == 100. else "INSUFFICIENT")
    if meta["adapter"] not in PRIVATE_DEMO:
        readiness = "INSUFFICIENT"
    elif gate == "FAIL" or not attribution["reconciled"] or False in protection or meta["halt_flag"] or meta["supervisor_halt"]:
        readiness = "FAIL"
    elif gate == "PASS" and protection_pct == 100.0 and native_samples >= REQUIRED_NATIVE_STOPS:
        readiness = "PASS"
    else:
        readiness = "INSUFFICIENT"
    applied = [f"{iso(k[0])} {k[1]} {k[2]} {k[3]} {item['requested_qty']:.12g} → "
               f"{item['allowed_qty']:.12g} ({item['cause']})" for k in sorted(constraints)
               for item in constraints[k] if item["cause"] in ("venue_step", "venue_notional")]
    demo_return = closes[-1]["total_equity_usdt"] / demo_opening - 1 if demo_opening > 0 else None
    shadow_return, stressed_return = shadow["equity"] / capital - 1, stressed["equity"] / capital - 1
    return {"gate": gate, "run_id": run_id, "adapter": meta["adapter"],
            "live_readiness_gate": readiness, "native_stop_samples": native_samples,
            "required_native_stop_samples": REQUIRED_NATIVE_STOPS, "active_stop_protection_pct": protection_pct,
            "active_stop_checks": len(protection),
            "start": start, "end": end, "checked_at": checked_at, "signal_parity": score, "signal_pair_parity": pair_score,
            "signal_parity_pct": score, "action_parity_pct": action_score, "order_spec_parity": spec_score,
            "spec_order_samples": spec_samples, "missing_sizing_contexts": missing_states,
            "fee_funding_equity_attribution": attribution,
            "fee_funding_attribution_diff": {"fee_usdt": demo_fees - shadow_fees,
                                              "funding_usdt": funding - shadow["funding"]},
            "realized_vs_modeled_slippage_bps": {"realized": realized, "modeled": 10.,
                                                  "difference": realized - 10. if realized is not None else None},
            "stop_slippage_bps": {"fills": len(stop_slips), "median": median_slip, "modeled": 10.,
                                  "median_minus_modeled": median_slip - 10. if median_slip is not None else None,
                                  "mean": float(np.mean(stop_slips)) if stop_slips else None,
                                  "p95": float(np.percentile(stop_slips, 95)) if stop_slips else None,
                                  "worst": max(stop_slips, default=None),
                                  "worst_minus_modeled": max(stop_slips) - 10. if stop_slips else None},
            "warmup_anchors_utc": [{"effective": iso(ts), "anchor": iso(a)} for ts, a in segments],
            "order_parity": order_score, "stop_parity": stop_score, "uncovered_15m": uncovered,
            "signals": signal_count, "signal_timestamps": clock_count, "order_keys": len(keys), "missed_stops": missed_stops,
            "explained_order_differences": len(explained), "unexplained_order_differences": len(spec_diffs),
            "shadow_order_drift_count": len(bad_keys), "shadow_order_drift": [*differences, *explained],
            "shadow_action_drift_count": len(shadow_actions),
            "expected_stops": sum(len(rows) for k, rows in replay_groups.items() if k[-1] == "stop"),
            "slippage_bps": realized, "demo_fees": demo_fees,
            "shadow_fees": shadow_fees, "demo_funding": funding,
            "shadow_funding": shadow["funding"], "demo_return": demo_return,
            "shadow_return": shadow_return, "realized_slippage_return": stressed_return,
            "net_return_tracking_error": demo_return - shadow_return if demo_return is not None else None,
            "realized_slippage_tracking_error": demo_return - stressed_return if demo_return is not None else None,
            "diagnostics": [*missing_signal, *missing_actions, *spec_diffs, *equity_issues, *feed_differences],
            "constraints": [*explained, *applied],
            "audit": [r["category"] + " · " + r["detail"] for r in audit]}


def report(result, path=OUT):
    lines = ["# Phase 3 shadow parity", "", f"Gate **{result['gate']}**.", "",
             f"Run identity **{result['run_id']}** with adapter **{result['adapter']}**.", "",
             f"Checked UTC {iso(result['checked_at'])}.", "",
             f"Live readiness **{result['live_readiness_gate']}**. Verified private Demo native stop fills "
             f"**{result['native_stop_samples']} / {result['required_native_stop_samples']}**.", ""]
    if "why" in result:
        lines += [result["why"], "",
                  tabulate([[name, "No eligible observations"] for name in ("signal_parity_pct", "order_spec_parity",
                            "stop_parity", "stop_slippage_bps", "fee_funding_equity_attribution")],
                           headers=["Measure", "Observed"], tablefmt="github")]
    else:
        totals = result["fee_funding_equity_attribution"]
        orders = totals["order_deltas"]
        settlements = totals["funding_deltas"]
        lines += [f"Measured UTC window {iso(result['start'])} to {iso(result['end'])} (exclusive).", "",
                  tabulate([[k, v] for k, v in result.items()
                            if k not in ("gate", "run_id", "adapter", "start", "end", "checked_at", "diagnostics", "constraints", "audit",
                                         "shadow_order_drift",
                                         "fee_funding_equity_attribution", "stop_slippage_bps")],
                           headers=["Measure", "Observed"], tablefmt="github"), "",
                  "Slippage is notional-weighted. Shadow uses the frozen 10 bps model and a second replay at the "
                  "observed average adverse slippage, floored at zero. The last real marked equity is measured "
                  "before the shadow engine's synthetic terminal close. The hard gate checks signals, cooldown and deadband, "
                  "and each bar's order sizing from recorded Demo state. The 10 bps path's order and stop drift "
                  "are model tracking metrics. Missing historical sizing state leaves the hard gate insufficient.",
                  "", "## stop_slippage_bps", "",
                  tabulate(result["stop_slippage_bps"].items(), headers=["Measure", "Observed"], tablefmt="github"),
                  "", "## fee_funding_equity_attribution", "",
                  "Deltas are Demo minus shadow in USDT. Fees and slippage are costs. Reference-price PnL uses recorded "
                  "reference fills and the last closed mark for any remaining quantity. Demo equity is independently "
                  "rebuilt from its own fills, fees and settlements at every completed 15m close. An absolute residual above "
                  "0.01 USDT or missing Demo ledger evidence fails reconciliation.", "",
                  tabulate([(k, v) for k, v in totals.items() if k not in ("order_deltas", "funding_deltas")],
                           headers=["Measure", "Observed"], tablefmt="github", floatfmt=".8f"), "",
                  "### Order cost deltas", "",
                  tabulate(orders, headers=["Bar UTC", "Symbol", "Side", "Reason", "Fee delta", "Slippage delta"],
                           tablefmt="github", floatfmt=".8f") if orders else "No order cost deltas.", "",
                  "### Funding deltas", "",
                  tabulate(settlements, headers=["Settlement UTC", "Symbol", "Demo", "Shadow", "Signed delta"],
                           tablefmt="github", floatfmt=".8f") if settlements else "No funding deltas.",
                  "", "## Differences", "", *(["- " + s for s in result["diagnostics"]] or ["None recorded."]),
                  "", "## Order drift against the independent 10 bps shadow", "",
                  *(["- " + s for s in result["shadow_order_drift"]] or ["None recorded."]),
                  "", "## Venue constraints", "", *(["- " + s for s in result["constraints"]] or ["None recorded."]),
                  "", "## Runner events", "", *(["- " + s for s in result["audit"]] or ["None recorded."])]
    atomic_bytes(Path(path), ("\n".join(lines) + "\n").encode("utf-8-sig"))
    return result
