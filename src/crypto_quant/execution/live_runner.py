"""Deterministic 15m heartbeat and 4H execution using the frozen trend rules."""
from collections import Counter
from contextlib import nullcontext
from copy import copy
from dataclasses import asdict, replace
from hashlib import blake2s
import json
import math
import re

import numpy as np
import pandas as pd

from ..config import BAR_MS, FUND_MS, ROOT, SYMBOLS
from ..oos_protocol import FROZEN_FILES, REGISTERED_SHA256, digest
from ..strategies.trend_strategies import T2_LO, TrendPolicy, four_hour_features
from ..trend_engine import Campaign, EPS, Ledger, SLIPPAGE, TAKER, eligible_targets
from ..engine import Bar
from .adapters import Stop, round_step
from .market import FOUR_HOURS, STALE_MS, FeedError, boundary_for

MAX_ORDERS = 8
MAX_DRAWDOWN = 0.15
MAINTENANCE = 0.005
DB_DEFAULT = ROOT / "data" / "demo" / "demo_trading.db"


def verify_frozen(root=ROOT):
    raw = (root / "artifacts" / "oos" / "preregistered_protocol.md").read_bytes()
    if digest(raw.replace(b"\r\n", b"\n")) != REGISTERED_SHA256:
        raise ValueError("Frozen preregistration hash mismatch")
    match = re.search(r"~~~json\s*({.*?})\s*~~~", raw.decode("utf-8-sig"), re.S)
    expected = json.loads(match.group(1))["sha256"]
    for path in FROZEN_FILES:
        if digest((root / path).read_bytes()) != expected[path]:
            raise ValueError(f"Frozen code hash mismatch: {path}")
    return expected["src/crypto_quant/strategies/trend_strategies.py"]


def client_id(run, ts, symbol, leg):
    return "q" + blake2s(f"{run}|{ts}|{symbol}|{leg}".encode(), digest_size=16).hexdigest()


def clean(value):
    if isinstance(value, dict):
        return {k: clean(v) for k, v in value.items()}
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    if isinstance(value, (float, np.floating)) and not math.isfinite(value):
        return None
    return value


class Clock:
    def __init__(self, origin):
        self.origin = origin

    def __getitem__(self, idx):
        return self.origin + idx * BAR_MS


class Book(Ledger):
    """Reuse the frozen accounting and sizing; bind order execution to an adapter."""

    def __init__(self, runner, meta):
        super().__init__(meta["initial_capital_usdt"], SLIPPAGE, MAINTENANCE, np.array([meta["started_utc"]]))
        state = json.loads(meta["state_json"])
        self.times = Clock(meta["started_utc"])
        self.years = Counter()
        self.runner = runner
        self.run_id = meta["run_id"]
        self.cooldowns = state.get("cooldowns", {})
        self.stop_ids = {s: Stop(**v) for s, v in state.get("stops", {}).items()}
        self.cash = state.get("cash", self.capital)
        self.pos = {s: Campaign(**p) for s, p in state.get("positions", {}).items()}
        self.real_fill = None
        if not runner.adapter.remote:
            runner.adapter.stops = {stop.client_id: stop for stop in self.stop_ids.values()}

    def transact(self, qty, ref, direction, idx, discretionary):
        if self.real_fill is None:
            return super().transact(qty, ref, direction, idx, discretionary)
        fill = self.real_fill
        price = fill.price
        slip = (price - ref) * qty * direction
        self.cash -= fill.fee + slip
        self.friction += fill.fee + slip
        self.counts["execution_orders"] += 1
        self.turnover += qty * price
        if discretionary:
            self.min_order = min(self.min_order, qty * price)
        return price, fill.fee, slip

    def add(self, symbol, side, quantity, bar, target, idx):
        if side != 1:
            return
        reason = "resize_up" if symbol in self.pos else "entry"
        at = self.times[idx]
        if self.runner.halted():
            self.runner.constraint(at, symbol, side, reason, quantity, 0., "halt_new_entries")
            return
        approx = self.runner.quote(symbol, side, bar.open)
        actual = round_step(quantity, self.runner.adapter.symbol_rules[symbol].step)
        if self.gross() + actual * bar.mark_open > (
                self.equity() + actual * (bar.mark_open - approx) - actual * approx * TAKER + EPS):
            self.runner.constraint(at, symbol, side, reason, quantity, 0., "marked_leverage_cap")
            return
        pending = {"symbol": symbol, "ref": bar.open, "idx": idx, "gap": target.trail_gap}
        if self.runner.adapter.remote:
            self.runner.private_checkpoint(self, pending)
        try:
            found = self.runner.order(self, symbol, side, quantity, bar.open, idx, reason, False)
        except Exception:
            if self.runner.adapter.remote:
                self.runner.recover_ack(self, pending, self.times[idx])
            raise
        if found is None:
            self.runner.private_checkpoint(self)
            return
        self.real_fill = found
        try:
            super().add(symbol, side, found.quantity, bar, target, idx)
        finally:
            self.real_fill = None
        self.runner.private_checkpoint(self)
        # The frozen initial stop uses the opening reference and its ATR distance.
        self.runner.protect(self, symbol, self.times[idx], bar.open)
        mark = self.pos.get(symbol)
        if mark and self.gross() > self.equity() + EPS:
            self.runner.journal.halt(self.times[idx], "actual fill exceeded marked leverage cap")
            self.reduce(mark, mark.qty, bar.open, idx, "leverage_exit", "open")

    def reduce(self, position, quantity, ref, idx, reason, phase, discretionary=False):
        risk_exit = reason in ("stop", "liquidation", "leverage_exit", "emergency")
        protective = risk_exit or (reason == "signal_exit" and quantity >= position.qty - EPS)
        found = self.runner.order(self, position.symbol, -position.side, quantity, ref, idx,
                                  reason, True, protective=protective)
        if found is None:
            return
        self.real_fill = found
        try:
            executed = (position.qty if math.isclose(found.quantity, position.qty, abs_tol=EPS, rel_tol=0)
                        else found.quantity)
            super().reduce(position, executed, ref, idx, reason, phase)
        finally:
            self.real_fill = None
        if reason in ("stop", "liquidation") and position.symbol not in self.pos:
            self.cooldowns[position.symbol] = position.side
        self.runner.private_checkpoint(self)
        if reason != "emergency":
            self.runner.protect(self, position.symbol, self.times[idx], ref)

    def export(self):
        return {"positions": {s: asdict(p) for s, p in self.pos.items()}, "cash": self.cash,
                "cooldowns": self.cooldowns, "stops": {s: asdict(p) for s, p in self.stop_ids.items()}}


class LiveRunner:
    def __init__(self, journal, adapter, capital=300, *, hashes=verify_frozen):
        if not math.isfinite(capital) or capital < 10:
            raise ValueError("Starting USDT capital must be finite and at least 10")
        self.journal, self.adapter, self.capital = journal, adapter, capital
        self.hashes = hashes
        self.code_hash = hashes()
        self.current = None

    def halted(self):
        meta = self.journal.meta()
        return bool(meta["halt_flag"] or meta["supervisor_halt"])

    def private_checkpoint(self, book, pending=None):
        if self.adapter.remote:
            self.journal.db.execute("UPDATE account_meta SET state_json=? WHERE slot=1",
                                    (json.dumps({**book.export(), "pending_buy": pending}, allow_nan=False),))

    def recover_ack(self, book, pending, at):
        """Protect an observed exposure after an ambiguous market acknowledgement. Never resend the buy."""
        self.journal.halt(at, "ambiguous private buy acknowledgement")
        symbol, idx, ref = pending["symbol"], pending["idx"], pending["ref"]
        if not self.journal.db.execute("SELECT 1 FROM orders_and_fills WHERE run_id=? AND symbol=? AND side='buy' "
                                       "AND ts_utc=? AND status='intent'", (book.run_id, symbol, book.times[idx])).fetchone():
            self.private_checkpoint(book)
            return
        _, equity, observed = self.adapter.account()
        state = observed.get(symbol)
        prior = book.pos.get(symbol)
        if state and state[0] > (prior.qty if prior else 0) + EPS:
            qty, price, mark = state
            position = prior or Campaign(symbol, 1, idx, qty, price, price, mark, None, ref, pending["gap"], False)
            position.qty, position.isolated_entry, position.basis, position.mark = qty, price, price, mark
            position.trail()
            book.pos[symbol] = position
            for owned, local in book.pos.items():
                if owned in observed:
                    local.mark = observed[owned][2]
            book.cash = equity - sum(p.qty * p.side * (p.mark - p.basis) for p in book.pos.values())
            self.private_checkpoint(book)
            self.protect(book, symbol, at, ref)
            self.journal.audit(at, "venue_recovery", f"{symbol} observed quantity protected after ambiguous acknowledgement")
        self.private_checkpoint(book)

    def quote(self, symbol, direction, ref):
        if self.adapter.name == "mock":
            return ref * (1 + direction * SLIPPAGE)
        quotes = getattr(self.adapter, "quotes", {})
        if symbol not in quotes:
            return ref * (1 + direction * SLIPPAGE)
        return quotes[symbol][int(direction > 0)]

    def constraint(self, at, symbol, direction, reason, requested, allowed, cause):
        self.journal.audit(at, "order_constraint", json.dumps({
            "symbol": symbol, "side": "buy" if direction > 0 else "sell", "reason": reason,
            "requested_qty": requested, "allowed_qty": allowed, "cause": cause}, allow_nan=False))

    def order(self, book, symbol, direction, qty, reference, idx, reason, reduce_only, *, protective=False):
        at = int(book.times[idx])
        rules = self.adapter.symbol_rules[symbol]
        original = qty
        qty = round_step(qty, rules.step)
        if qty <= EPS:
            self.constraint(at, symbol, direction, reason, original, 0., "venue_step")
            return None
        if not protective:
            if self.halted() and not reduce_only:
                self.constraint(at, symbol, direction, reason, original, 0., "halt_new_entries")
                return None
            if self.journal.count_orders(book.run_id, at) >= MAX_ORDERS:
                self.constraint(at, symbol, direction, reason, original, 0., "utc_order_limit")
                return None
            quote = self.quote(symbol, direction, reference)
            if qty * min(quote, reference) < rules.minimum:
                self.constraint(at, symbol, direction, reason, original, 0., "venue_notional")
                return None
        active = book.stop_ids.get(symbol)
        cid = (active.client_id if reason == "stop" and active and not self.adapter.remote else
               client_id(book.run_id, at, symbol, reason))
        previous = self.journal.db.execute(
            "SELECT 1 FROM orders_and_fills WHERE run_id=? AND client_order_id=? AND status IN "
            "('intent','filled','partial')", (book.run_id, cid)).fetchone()
        if previous:
            self.journal.halt(at, f"{symbol} duplicate or unresolved order identity")
            return None
        event = {"run_id": book.run_id, "order_id": None, "client_order_id": cid, "symbol": symbol,
                 "side": "buy" if direction > 0 else "sell",
                 "order_type": "STOP_MARKET" if reason == "stop" and not self.adapter.remote else "MARKET",
                 "requested_qty": qty, "filled_qty": 0., "ref_open_price": reference, "fill_price": None,
                 "realized_slippage_bps": None, "fee_usdt": None, "ts_utc": at,
                 "reason": reason, "protective": int(protective), "venue_ts_utc": None}
        self.journal.row("orders_and_fills", {**event, "status": "intent"})
        modeled = reason in ("stop", "liquidation", "leverage_exit", "emergency") and not self.adapter.remote
        fill = self.adapter.market(cid, symbol, direction, qty, reference, reduce_only, modeled=modeled)
        if not (0 < fill.quantity <= qty + 1e-8 and fill.price > 0 and math.isfinite(fill.fee)):
            self.journal.halt(at, f"{symbol} invalid execution response")
            raise RuntimeError("A venue execution could not be reconciled")
        self.fill_row(event, fill)
        if reason == "stop" and not self.adapter.remote and active and fill.quantity + EPS >= qty:
            self.adapter.cancel_stop(active)
        if fill.quantity + 1e-8 < qty:
            self.journal.halt(at, f"{symbol} partial fill; native protection and operator review required")
        elif qty != original:
            self.constraint(at, symbol, direction, reason, original, qty, "venue_step")
        return fill

    def fill_row(self, event, fill):
        ref, direction = event["ref_open_price"], (1 if event["side"] == "buy" else -1)
        self.journal.row("orders_and_fills", {**event, "order_id": fill.order_id,
            "status": "filled" if fill.quantity + 1e-8 >= event["requested_qty"] else "partial",
            "filled_qty": fill.quantity, "fill_price": fill.price, "fee_usdt": fill.fee,
            "realized_slippage_bps": direction * (fill.price / ref - 1) * 10_000,
            "venue_ts_utc": fill.venue_ms})

    def protect(self, book, symbol, at, reference):
        previous = book.stop_ids.get(symbol)
        position = book.pos.get(symbol)
        opens = self.adapter.open_stops()
        if position is None:
            if previous:
                if previous.client_id in opens:
                    self.adapter.cancel_stop(previous)
                    self.stop_row(book, previous, at, "cancelled")
                book.stop_ids.pop(symbol)
            return
        if position.stop is None:
            self.journal.halt(at, f"{symbol} missing calculated catastrophe stop")
            raise RuntimeError("Position has no frozen stop threshold")
        rules = self.adapter.symbol_rules[symbol]
        quantity = round_step(position.qty, rules.step)
        trigger = round_step(position.stop, rules.tick, up=True)
        if previous and previous.quantity == quantity and previous.trigger == trigger and opens.get(previous.client_id) == previous:
            position.stop = trigger
            return
        if previous and previous.client_id not in opens:
            self.journal.halt(at, f"{symbol} existing server stop is missing")
        identifier = client_id(book.run_id, at, symbol, f"stop:{quantity:.12g}:{trigger:.12g}")
        change = Stop(identifier, symbol, quantity, trigger)
        try:
            if change.client_id not in opens:
                self.adapter.place_stop(change)
            if self.adapter.open_stops().get(change.client_id) != change:
                raise RuntimeError("Server did not confirm the exact protective stop")
        except Exception:
            self.journal.halt(at, f"{symbol} failed protective stop placement or verification")
            if self.adapter.remote:
                # Market reduce only after a confirmed uncovered position. Existing protection stays armed.
                old = opens.get(previous.client_id) if previous else None
                if old is None or old.quantity + EPS < position.qty:
                    book.reduce(position, position.qty, reference, (at - book.times.origin) // BAR_MS,
                                "emergency", "open")
            raise
        book.stop_ids[symbol] = change
        position.stop = trigger
        self.stop_row(book, change, at, "armed")
        self.private_checkpoint(book)
        if previous and previous.client_id != change.client_id and previous.client_id in opens:
            self.adapter.cancel_stop(previous)
            self.stop_row(book, previous, at, "cancelled")

    def stop_row(self, book, stop, at, status):
        self.journal.row("orders_and_fills", {"run_id": book.run_id, "order_id": stop.client_id,
            "client_order_id": stop.client_id, "symbol": stop.symbol, "side": "sell", "order_type": "STOP_MARKET",
            "requested_qty": stop.quantity, "filled_qty": 0., "ref_open_price": stop.trigger,
            "status": status, "ts_utc": at, "reason": "catastrophe", "protective": 1})

    def reconciled(self, book, at, *, stop_events=None):
        _, equity, positions = self.adapter.account()
        for symbol in set(positions).difference(book.pos):
            self.journal.halt(at, f"{symbol} unexplained venue position on reconciliation")
            raise RuntimeError("Private position is absent from the durable runner checkpoint")
        for symbol, position in list(book.pos.items()):
            live = positions.get(symbol)
            if live is None:
                stop = book.stop_ids.get(symbol)
                realized = self.adapter.stop_fill(stop) if stop else None
                if realized is not None:
                    if realized.venue_ms is None or not math.isclose(realized.quantity, position.qty, abs_tol=1e-8):
                        self.journal.halt(at, f"{symbol} native stop lacks a full timestamped fill")
                        raise RuntimeError("Private stop execution does not reconcile")
                    self.fill_row({"run_id": book.run_id, "symbol": symbol, "client_order_id": stop.client_id,
                        "side": "sell", "order_type": "STOP_MARKET", "requested_qty": stop.quantity,
                        "ref_open_price": stop.trigger, "reason": "stop", "ts_utc": at,
                        "protective": 1}, realized)
                    book.cooldowns[symbol] = position.side
                    if stop_events is not None:
                        stop_events[symbol] = realized
                else:
                    self.journal.halt(at, f"{symbol} unexplained remote exit")
                    raise RuntimeError("Private exit is absent from the native stop journal")
                del book.pos[symbol]
            elif not math.isclose(live[0], position.qty, rel_tol=0, abs_tol=1e-8):
                self.journal.halt(at, f"{symbol} venue quantity differs from local state")
                raise RuntimeError("Private quantity does not reconcile")
            else:
                position.isolated_entry, position.mark = live[1:]
        # Book basis is the model's reference price. Map venue equity to that basis
        # so actual entry slippage is neither lost nor charged twice on resync.
        book.cash = equity - sum(p.qty * p.side * (p.mark - p.basis) for p in book.pos.values())
        return equity

    def remember(self, interval, fields):
        for symbol, frame in fields.items():
            for row in frame.to_dict("records"):
                self.journal.row("candles", {"interval": interval, "symbol": symbol, "open_ms": row["open_ms"],
                                             "payload": json.dumps(clean(row), allow_nan=False)})

    def remember_funding(self, symbol, frame):
        for item in frame.to_dict("records"):
            self.journal.row("funding_source", {"symbol": symbol, "source_ms": item["source_ms"],
                                              "payload": json.dumps(clean(item), allow_nan=False)})

    def warm(self, book, boundary, now):
        cutoff = boundary // FOUR_HOURS * FOUR_HOURS
        if self.current == cutoff:
            return self.frames
        anchor = self.journal.meta()["warmup_start"]
        newest = {row["symbol"]: row["latest"] for row in self.journal.db.execute(
            "SELECT symbol,MAX(open_ms) AS latest FROM candles WHERE interval='4h' GROUP BY symbol")}
        first = min(newest.get(symbol, anchor - FOUR_HOURS) + FOUR_HOURS for symbol in SYMBOLS)
        if first < cutoff:
            inputs = self.adapter.feed.warm(first, cutoff, now)
            for symbol, data in inputs.items():
                self.remember("4h", {symbol: data["four"]})
                self.remember_funding(symbol, data["funding"])
        frames = {}
        for symbol in SYMBOLS:
            candles = [json.loads(row[0]) for row in self.journal.db.execute(
                "SELECT payload FROM candles WHERE interval='4h' AND symbol=? AND open_ms>=? AND open_ms<? "
                "ORDER BY open_ms", (symbol, anchor, cutoff))]
            rates = [json.loads(row[0]) for row in self.journal.db.execute(
                "SELECT payload FROM funding_source WHERE symbol=? AND source_ms<=? ORDER BY source_ms",
                (symbol, now))]
            expected = np.arange(anchor, cutoff, FOUR_HOURS)
            if not np.array_equal([row["open_ms"] for row in candles], expected):
                if now - cutoff > STALE_MS:
                    self.journal.halt(boundary, "4h candle feed stale")
                raise FeedError(f"Incomplete closed 4h grid for {symbol}")
            frames[symbol] = four_hour_features(pd.DataFrame(candles),
                pd.DataFrame(rates, columns=["settlement_ms", "source_ms", "funding_rate"]))
        self.current, self.frames = cutoff, frames
        return frames

    def equity_guard(self, book, stamp):
        equity = book.equity()
        peak = self.journal.peak(equity)
        if equity <= 0 or (peak > 0 and equity / peak <= 1 - MAX_DRAWDOWN + 1e-12):
            self.journal.halt(stamp, "15% marked drawdown")
        return equity

    def snapshots(self, book, stamp):
        equity = self.equity_guard(book, stamp)
        unrealized = (sum(p.qty * p.side * (p.mark - p.isolated_entry) for p in book.pos.values())
                      if self.adapter.remote else equity - book.cash)
        numbers = {"run_id": book.run_id, "ts_utc": stamp, "cash_usdt": equity - unrealized,
                   "unrealized_pnl": unrealized, "total_equity_usdt": equity,
                   "gross_leverage": book.gross() / equity if equity > 0 else 0.0}
        opens = self.adapter.open_stops()
        for symbol, short in zip(SYMBOLS, ("btc", "eth")):
            position, stop = book.pos.get(symbol), book.stop_ids.get(symbol)
            numbers[f"{short}_qty"] = position.qty if position else 0.
            numbers[f"active_{short}_stop"] = stop.trigger if stop and stop.client_id in opens else None
        self.journal.row("equity_snapshots", numbers)

    def funding(self, book, bars, boundary, now):
        if boundary % FUND_MS or not book.pos:
            return
        for symbol, pos in book.pos.items():
            frame = self.adapter.feed.funding(symbol, boundary, now + 1)
            selected = frame.loc[frame.settlement_ms == boundary]
            if len(selected) != 1:
                raise FeedError(f"{symbol} current funding publication is pending")
            self.remember_funding(symbol, selected)
            rate = float(selected.funding_rate.iloc[0])
            if self.adapter.remote:
                amount = self.adapter.funding_cashflow(symbol, boundary)
                if amount is None:
                    raise FeedError(f"{symbol} venue funding ledger is pending")
            else:
                previous = pos.funding
                book.apply_funding(pos, rate)
                amount = pos.funding - previous
            self.journal.row("funding_events", {"run_id": book.run_id, "settlement_utc": boundary, "symbol": symbol,
                "mark_price": bars[symbol].mark_open, "position_qty": pos.qty, "funding_rate": rate, "cashflow_usdt": amount})

    def decisions(self, book, boundary, frames):
        stamp = boundary - 1
        policy = TrendPolicy(T2_LO, {s: table.tail(1) for s, table in frames.items()})
        policy.cooldowns = book.cooldowns
        raw = policy.targets(stamp, book.pos)
        accepted = eligible_targets(raw, book.pos, book.equity(), Counter())
        ratios = sum(abs(target.weight) for target in raw.values() if target.weight is not None)
        for symbol, target in raw.items():
            row = policy.rows[symbol][stamp]
            chosen = accepted.get(symbol)
            reason = ("unavailable" if target.weight is None else "deadband" if chosen and chosen.weight is None
                      else "flat_target" if target.weight == 0 else "eligible")
            self.journal.row("signal_snapshots", clean({"run_id": book.run_id, "timestamp_4h_utc": stamp,
                "symbol": symbol, "score_S": row.score, "vol_ann": row.vol, "atr24": row.atr, "fr_72h_ann": row.funding,
                "raw_target_w": target.weight, "capped_target_w": target.weight / max(1., ratios)
                  if target.weight is not None else None, "cooldown_active": int(bool(book.cooldowns.get(symbol))),
                "action_reason": reason}))
        return accepted

    def close_previous(self, book, closed, start, boundary, had_state):
        if self.adapter.remote:
            pre_open = copy(book)
            pre_open.pos = {s: replace(p, mark=float(closed[s].mark_close.iloc[-1])) for s, p in book.pos.items()}
            pre_open.cooldowns, pre_open.stop_ids = book.cooldowns.copy(), book.stop_ids.copy()
            stops = {}
            self.reconciled(book, boundary - 1, stop_events=stops)
            for symbol, fill in stops.items():
                if fill.venue_ms < boundary:
                    pos = pre_open.pos.pop(symbol)
                    pre_open.stop_ids.pop(symbol)
                    pre_open.cooldowns[symbol] = pos.side
                    pre_open.cash += fill.quantity * pos.side * (fill.price - pos.basis) - fill.fee
            self.snapshots(pre_open, boundary - 1)
            return pre_open
        if not had_state:
            self.snapshots(book, boundary - 1)
            return book
        rows = {s: {r.open_ms: r for r in table.itertuples(index=False)} for s, table in closed.items()}
        for at in range(start, boundary, BAR_MS):
            bars = {s: Bar(row.open, row.high, row.low, row.close, row.mark_open, row.mark_high, row.mark_low,
                           row.mark_close, 0., row.available, np.nan) for s, group in rows.items() for row in [group[at]]}
            idx = (at - book.times.origin) // BAR_MS
            if at > start and at % FUND_MS == 0 and book.pos:
                for s, p in book.pos.items():
                    p.mark = bars[s].mark_open
                self.funding(book, bars, at, boundary - 1)
            for symbol, position in list(book.pos.items()):
                book.intrabar(position, bars[symbol], idx)
                if symbol in book.pos and math.isfinite(bars[symbol].mark_close):
                    position.mark = bars[symbol].mark_close
            book.cap(bars, idx, "close")
            self.snapshots(book, at + BAR_MS - 1)
        return book

    def cycle(self, now):
        boundary = boundary_for(now)
        try:
            if self.hashes() != self.code_hash:
                raise ValueError("Frozen code changed since startup")
        except (ValueError, OSError) as exc:
            self.journal.halt(boundary, "frozen strategy or configuration hash mismatch")
            raise
        meta = self.journal.meta()
        if meta is not None and meta["last_boundary"] is not None and boundary <= meta["last_boundary"]:
            return {"status": "duplicate", "boundary": boundary}
        anchor = boundary // FOUR_HOURS * FOUR_HOURS - 300 * FOUR_HOURS
        meta = self.journal.create(self.adapter.name, self.capital, self.code_hash, boundary, anchor)
        if self.adapter.remote and meta["phase"] == "executing":
            self.journal.halt(boundary, "interrupted private cycle; reconcile execution journal")
        last = meta["last_boundary"]
        start = last if last is not None else boundary - BAR_MS
        if boundary - start > BAR_MS:
            self.journal.halt(boundary, "missed 15m heartbeat; retrospective entries disabled")
        if self.adapter.remote:
            self.journal.db.execute("UPDATE account_meta SET phase='executing' WHERE slot=1")
        try:
            if self.adapter.symbol_rules is None:
                self.adapter.start()
            with (nullcontext() if self.adapter.remote else self.journal.atomic()):
                book = Book(self, meta)
                if self.adapter.remote:
                    pending = json.loads(meta["state_json"]).get("pending_buy")
                    if pending:
                        self.recover_ack(book, pending, boundary)
                if self.adapter.remote and last is None:
                    cash, equity, positions = self.adapter.account()
                    if positions or abs(equity - self.capital) > 0.05:
                        self.journal.halt(boundary, "demo startup requires the configured flat account balance")
                        raise RuntimeError("Demo startup requires the configured flat account balance")
                    book.cash = cash
                closed = self.adapter.feed.closed(start, boundary)
                if any(not np.array_equal(frame.open_ms, np.arange(start, boundary, BAR_MS))
                       for frame in closed.values()):
                    raise FeedError("Unexpected closed 15m grid")
                if any(not bool(frame.available.iloc[-1]) for frame in closed.values()):
                    raise FeedError("Latest 15m trade/mark bar is missing")
                self.remember("15m", closed)
                pre_open = self.close_previous(book, closed, start, boundary, last is not None)
                if self.adapter.remote:
                    for symbol in sorted(book.pos.keys() | book.stop_ids.keys()):
                        pos = book.pos.get(symbol)
                        self.protect(book, symbol, boundary, pos.mark if pos else 0.)
                try:
                    frames = self.warm(book, boundary, now)
                except FeedError as exc:
                    if now - boundary // FOUR_HOURS * FOUR_HOURS <= STALE_MS:
                        raise
                    self.journal.halt(boundary, "4h candle feed stale")
                    self.journal.audit(boundary, "api_error", str(exc))
                    frames = None
                strategy_tick = boundary % FOUR_HOURS == 0 and now - boundary <= STALE_MS
                targets = self.decisions(pre_open, boundary, frames) if strategy_tick and frames is not None else {}
                if self.adapter.remote:
                    opened_stops = pre_open.pos.keys() - book.pos.keys()
                    book.cooldowns.update({s: side for s, side in pre_open.cooldowns.items() if s not in opened_stops})
                    for symbol in opened_stops:
                        targets.pop(symbol, None)
                if boundary % FOUR_HOURS == 0 and not strategy_tick:
                    self.journal.audit(boundary, "late_decision", "4h opening opportunity expired")
                bars = self.adapter.feed.opening(boundary)
                idx = (boundary - book.times.origin) // BAR_MS
                for symbol, pos in book.pos.items():
                    pos.mark = bars[symbol].mark_open
                self.funding(pre_open, bars, boundary, now)
                self.adapter.prepare_quotes()
                if self.adapter.remote:
                    for symbol, mark in self.adapter.risk_marks.items():
                        bars[symbol] = replace(bars[symbol], mark_open=mark)
                        if symbol in book.pos:
                            book.pos[symbol].mark = mark
                self.equity_guard(book, boundary)
                for symbol, pos in list(book.pos.items()):
                    target = targets.get(symbol)
                    if target and target.trail_gap is not None:
                        pos.gap = target.trail_gap
                        pos.best = max(pos.best, target.trail_close)
                        pos.trail()
                    if book.open_risk(pos, bars[symbol], idx):
                        targets.pop(symbol, None)
                    elif symbol in book.pos:
                        self.protect(book, symbol, boundary, bars[symbol].open)
                book.cap(bars, idx, "open")
                book.apply_targets(targets, bars, idx)
                if self.adapter.remote:
                    self.reconciled(book, boundary)
                    book.cap(bars, idx, "open")
                self.snapshots(book, boundary)
                self.journal.state(boundary, book.export())
        except FeedError as exc:
            self.current = None
            if ("4h grid" in str(exc) and now - boundary // FOUR_HOURS * FOUR_HOURS > STALE_MS) or now - boundary > STALE_MS:
                self.journal.halt(boundary, "15m/4h feed stale")
            self.journal.error(boundary, str(exc))
            raise
        except Exception as exc:
            self.current = None
            self.journal.error(boundary, type(exc).__name__)
            raise
        return {"status": "ok", "boundary": boundary, "strategy_cycle": strategy_tick,
                "halted": self.halted(), "equity": book.equity(),
                "gross": book.gross(), "positions": len(book.pos), "orders": book.counts["execution_orders"]}
