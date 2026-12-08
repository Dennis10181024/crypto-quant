"""Closed-candle target replay and intrabar server-side orders on the Phase 1 tape."""
from collections import Counter
from dataclasses import dataclass, replace
from math import isfinite

import numpy as np

from .config import guard_timestamps
from .engine import funding_pnl, stop_reference, stop_touched

TAKER = 0.00055
SLIPPAGE = 0.0010
MIN_NOTIONAL = 10.0
EPS = 1e-9


@dataclass
class Campaign:
    symbol: str
    side: int
    opened: int
    qty: float
    basis: float
    isolated_entry: float
    mark: float
    stop: float | None
    best: float | None
    gap: float | None
    structural: bool
    risk: float = 0.0
    notional: float = 0.0
    funding: float = 0.0
    margin_funding: float = 0.0
    gross: float = 0.0
    fees: float = 0.0
    slippage: float = 0.0
    insurance: float = 0.0
    partial: bool = False
    partial_at: int | None = None
    weight_sum: float = 0.0
    observed_bars: int = 0

    @property
    def margin(self):
        return self.qty * self.isolated_entry

    def breached(self, mark, maintenance):
        pocket_equity = self.margin + self.margin_funding + self.qty * self.side * (mark - self.isolated_entry)
        return pocket_equity <= self.qty * mark * maintenance

    def liquidation_price(self, maintenance):
        return ((self.side - 1) * self.isolated_entry - self.margin_funding / self.qty) / (self.side - maintenance)

    def trail(self):
        if self.best is None or self.gap is None:
            return
        updated = self.best - self.side * self.gap
        if self.stop is None or self.side * (updated - self.stop) > 0:
            self.stop = updated


@dataclass
class TrendReplay:
    capital: float
    times: np.ndarray
    equity: np.ndarray
    gross_equity: np.ndarray
    gross_notional: np.ndarray
    long_weight: np.ndarray
    short_weight: np.ndarray
    trades: list
    counts: Counter
    max_close_leverage: float
    min_order_notional: float | None
    turnover: float
    annual_turnover: dict


class Ledger:
    def __init__(self, capital, slippage, maintenance, times):
        self.capital = self.cash = capital
        self.slippage = slippage
        self.maintenance = maintenance
        self.times = times
        self.pos = {}
        self.trades = []
        self.counts = Counter()
        self.friction = 0.0
        self.min_order = float("inf")
        self.turnover = 0.0
        self.annual_turnover = Counter()
        self.years = np.searchsorted([1609459200000, 1640995200000, 1672531200000, 1704067200000],
                                     times, side="right") + 2020

    def equity(self):
        return self.cash + sum(p.qty * p.side * (p.mark - p.basis) for p in self.pos.values())

    def gross(self):
        return sum(p.qty * p.mark for p in self.pos.values())

    def transact(self, quantity, ref, direction, idx, discretionary):
        executed = ref * (1 + direction * self.slippage)
        notion = quantity * executed
        fee = notion * TAKER
        slip = quantity * abs(executed - ref)
        self.turnover += notion
        self.annual_turnover[int(self.years[idx])] += notion
        self.cash -= fee + slip
        self.friction += fee + slip
        self.counts["execution_orders"] += 1
        if discretionary:
            if notion < MIN_NOTIONAL - EPS:
                raise AssertionError("Discretionary order below minimum notional")
            self.min_order = min(self.min_order, notion)
        return executed, fee, slip

    def add(self, symbol, side, quantity, bar, target, idx):
        mark = bar.mark_open
        ref = bar.open
        executed, fee, slip = self.transact(quantity, ref, side, idx, discretionary=True)
        p = self.pos.get(symbol)
        if p is None:
            structural = target.structural_stop is not None
            gap = 2.5 * target.risk_atr if structural else target.trail_gap
            best = None if structural else (target.trail_close if target.trail_close is not None else ref)
            stop = target.structural_stop
            if not structural and gap is not None:
                # The breakout close precedes entry. Initialize protection from the fill price.
                best = ref
                stop = best - side * gap
            p = Campaign(symbol, side, idx, quantity, ref, executed, mark, stop, best, gap, structural)
            self.pos[symbol] = p
            self.counts["entries"] += 1
        else:
            p.basis = (p.basis * p.qty + ref * quantity) / (p.qty + quantity)
            p.isolated_entry = (p.isolated_entry * p.qty + executed * quantity) / (p.qty + quantity)
            p.qty += quantity
            self.counts["resizes"] += 1
        if p.stop is not None:
            p.risk += quantity * max(0.0, side * (executed - p.stop))
        p.notional += quantity * executed
        p.fees += fee
        p.slippage += slip

    def reduce(self, p, quantity, ref, idx, reason, phase, discretionary=False):
        _, fee, slip = self.transact(quantity, ref, -p.side, idx, discretionary)
        gross = quantity * p.side * (ref - p.basis)
        allocated_funding = p.margin_funding * quantity / p.qty
        credit = 0.0
        if reason == "liquidation":
            pocket = quantity * p.isolated_entry + allocated_funding + quantity * p.side * (ref - p.isolated_entry)
            credit = max(0.0, fee + slip - pocket)
        p.margin_funding -= allocated_funding
        p.qty -= quantity
        p.gross += gross
        p.fees += fee
        p.slippage += slip
        p.insurance += credit
        self.cash += gross + credit
        self.friction -= credit
        self.counts[reason] += 1
        if p.qty > 0:
            return
        net = p.gross + p.funding - p.fees - p.slippage + p.insurance
        timestamp = int(self.times[idx])
        self.trades.append({
            "trade_id": f"{p.symbol}-{self.times[p.opened]}", "symbol": p.symbol,
            "side": "long" if p.side > 0 else "short",
            "fill_ms": int(self.times[p.opened]), "exit_ms": timestamp, "exit_phase": phase,
            "open_idx": p.opened, "close_idx": idx, "exit_reason": reason,
            "holding_bars": idx - p.opened + int(phase != "open"),
            "gross_pnl_usdt": p.gross, "net_pnl_usdt": net,
            "net_r_multiple": net / p.risk if p.risk > 0 else None, "taker_fees": p.fees,
            "maker_fees": 0.0, "slippage_cost": p.slippage, "funding_pnl": p.funding,
            "insurance_credit": p.insurance, "entry_notional": p.notional,
            "mean_weight": p.weight_sum / max(1, p.observed_bars),
        })
        del self.pos[p.symbol]

    def apply_funding(self, p, rate):
        if rate:
            flow = funding_pnl(p.side, p.qty, p.mark, rate)
            self.cash += flow
            self.friction -= flow
            p.funding += flow
            p.margin_funding += flow

    def cap(self, bars, idx, phase):
        if not self.pos or self.gross() <= self.equity() + EPS:
            return
        self.counts[f"cap_breach_{phase}"] += 1
        for p in sorted(self.pos.values(), key=lambda item: (-item.qty * item.mark, item.symbol)):
            if self.gross() <= self.equity() + EPS:
                break
            bar = bars[p.symbol]
            if bar.tradeable:
                self.reduce(p, p.qty, getattr(bar, phase), idx, "leverage_exit", phase)
        if self.pos and self.gross() > self.equity() + EPS:
            raise ValueError("A non-executable bar prevented restoring the portfolio leverage cap")

    def apply_targets(self, targets, bars, idx):
        if not targets:
            return
        desired = {}
        wallet = max(0.0, self.equity())
        for symbol, target in targets.items():
            bar = bars[symbol]
            if not bar.tradeable:
                self.counts["blocked_gap"] += 1
                continue
            p = self.pos.get(symbol)
            if target.weight is None:
                continue
            side = 1 if target.weight > 0 else -1
            if target.structural_stop is not None:
                if p is not None:
                    continue
                expected_entry = bar.open * (1 + side * self.slippage)
                distance = side * (expected_entry - target.structural_stop)
                if not 1.2 * target.risk_atr <= distance <= 4.5 * target.risk_atr:
                    self.counts["gap_outside_atr_bounds"] += 1
                    continue
                qty = wallet * 0.01 / distance
            else:
                qty = abs(target.weight) * wallet / bar.mark_open
            desired[symbol] = (side, qty, target)
        for symbol, (side, qty, _) in desired.items():
            p = self.pos.get(symbol)
            if p is None:
                continue
            bar = bars[symbol]
            if qty == 0 or p.side != side:
                self.reduce(p, p.qty, bar.open, idx, "signal_exit", "open")
            elif qty < p.qty:
                decrease = p.qty - qty
                if decrease * bar.open * (1 - side * self.slippage) >= MIN_NOTIONAL:
                    self.reduce(p, decrease, bar.open, idx, "resize_down", "open", discretionary=True)
                else:
                    self.counts["min_notional_skips"] += 1
        increases = []
        for symbol, (side, qty, target) in desired.items():
            remaining = self.pos[symbol].qty if symbol in self.pos else 0.0
            extra = qty - remaining
            if extra > EPS:
                bar = bars[symbol]
                exec_unit = bar.open * (1 + side * self.slippage)
                if extra * exec_unit < MIN_NOTIONAL:
                    self.counts["min_notional_skips"] += 1
                    continue
                equity_cost = abs(exec_unit - bar.mark_open) + TAKER * exec_unit
                existing = self.pos.get(symbol)
                stop = (existing.stop if existing is not None else target.structural_stop
                        if target.structural_stop is not None else
                        bar.open - side * target.trail_gap if target.trail_gap is not None else None)
                stress = stress_unit(side, bar.mark_open, stop, self.slippage) + equity_cost
                increases.append((symbol, side, extra, target, exec_unit, bar.mark_open + equity_cost,
                                  exec_unit + equity_cost, stress))
        if increases:
            capacity = max(0.0, self.equity() - self.gross())
            collateral = max(0.0, self.cash - sum(p.margin for p in self.pos.values()))
            stressed = max(0.0, self.equity() - sum(p.qty * stress_unit(p.side, p.mark, p.stop, self.slippage)
                                                       for p in self.pos.values()))
            scale = min(1.0, capacity / sum(q * unit for _, _, q, _, _, unit, _, _ in increases),
                        collateral / sum(q * locked for _, _, q, _, _, _, locked, _ in increases),
                        stressed / sum(q * stress for _, _, q, _, _, _, _, stress in increases))
            for symbol, side, qty, target, exec_unit, _, _, _ in increases:
                extra = qty * scale
                if extra * exec_unit >= MIN_NOTIONAL:
                    self.add(symbol, side, extra, bars[symbol], target, idx)
                else:
                    self.counts["min_notional_skips"] += 1
            if self.gross() > self.equity() + EPS:
                raise AssertionError("Target execution breached portfolio leverage cap")

    def open_risk(self, p, bar, idx):
        if not bar.tradeable:
            return None
        reason = None
        if p.breached(bar.mark_open, self.maintenance):
            reason = "liquidation"
        elif p.stop is not None and p.side * (bar.open - p.stop) <= 0:
            reason = "stop"
        elif p.structural and idx - p.opened >= 4 * 96:
            reason = "time_stop"
        if reason:
            self.reduce(p, p.qty, bar.open, idx, reason, "open")
        return reason

    def intrabar(self, p, bar, idx):
        if not bar.tradeable:
            return None
        side = p.side
        if p.stop is not None and stop_touched(side, p.stop, bar):
            ref = stop_reference(side, p.stop, bar.open)
            self.reduce(p, p.qty, ref, idx, "stop", "intrabar")
            return "stop"
        worst_mark = bar.mark_low if side > 0 else bar.mark_high
        if p.breached(worst_mark, self.maintenance):
            ref = min(bar.high, max(bar.low, p.liquidation_price(self.maintenance)))
            self.reduce(p, p.qty, ref, idx, "liquidation", "intrabar")
            return "liquidation"
        if p.structural:
            favorable = bar.high if side > 0 else bar.low
            if not p.partial:
                take = p.isolated_entry + side * 1.5 * p.risk / p.qty
                if side * (favorable - take) >= 0:
                    half = p.qty / 2
                    if half * take * (1 - side * self.slippage) < MIN_NOTIONAL:
                        self.counts["min_notional_skips"] += 1
                        return None
                    self.reduce(p, half, take, idx, "tp1", "intrabar", discretionary=True)
                    p.partial = True
                    p.partial_at = idx
                    p.stop = p.isolated_entry * (1 + side * 0.0012)
                    p.best = take
                    if stop_touched(side, p.stop, bar):
                        self.reduce(p, p.qty, p.stop, idx, "stop", "intrabar")
                        return "stop"
            elif p.partial_at != idx:
                p.best = side * max(side * p.best, side * favorable)
        return None


def stress_unit(side, mark, stop, slippage):
    """Capital use through the adverse stop mark and taker exit, as in Phase 1."""
    if stop is None:
        return mark
    adverse = max(0.0, stop_reference(side, stop, mark) * (1 - side * slippage))
    return adverse + side * (mark - adverse) + TAKER * adverse


def eligible_targets(raw, positions, equity, counts):
    """Compare proposed weight against the observed close, before seeing the next open."""
    combined = sum(abs(order.weight) for order in raw.values() if order.weight is not None)
    scale = max(1.0, combined)
    result = {}
    for symbol, target in raw.items():
        if target.weight is None:
            result[symbol] = target
            continue
        target = replace(target, weight=target.weight / scale) if scale > 1 else target
        p = positions.get(symbol)
        current = p.side * p.qty * p.mark / equity if p is not None and equity > 0 else 0.0
        if (target.structural_stop is None and target.weight != 0 and current * target.weight >= 0
                and (p is not None or target.deadband_on_entry)):
            if abs(target.weight - current) < target.rebalance_band:
                counts["deadband_skips"] += 1
                target = replace(target, weight=None)
        if target.weight is not None or target.trail_gap is not None:
            result[symbol] = target
    return result


def simulate_targets(tape, policy, capital=1000, slippage=SLIPPAGE, maintenance=0.005):
    guard_timestamps(tape.times)
    guard_timestamps(tape.closes)
    ledger = Ledger(capital, slippage, maintenance, tape.times)
    n = len(tape.times)
    events = np.flatnonzero(np.isin(tape.closes, list(policy.event_times)))
    cursor = 0
    raw = {}
    delayed_exits = {}
    curve = np.empty((5, n))
    peak = 0.0
    i = 0
    while i < n:
        if not ledger.pos and not raw and not delayed_exits:
            jump = int(events[cursor]) if cursor < len(events) else n
            if jump > i:
                curve[:, i:jump] = np.array([ledger.cash, ledger.cash + ledger.friction, 0, 0, 0])[:, None]
                i = jump
            if i == n:
                break
        current_event = cursor < len(events) and events[cursor] == i
        if ledger.pos or raw or delayed_exits:
            bars = {symbol: tape.get(symbol, i) for symbol in tape.fields}
            raw = {**delayed_exits, **raw}
            delayed_exits = {}
            for symbol, p in ledger.pos.items():
                if isfinite(bars[symbol].mark_open):
                    p.mark = bars[symbol].mark_open
                ledger.apply_funding(p, bars[symbol].funding)
            for symbol, p in list(ledger.pos.items()):
                bar = bars[symbol]
                target = raw.get(symbol)
                if target is not None and target.trail_gap is not None:
                    p.gap = target.trail_gap
                    close = target.trail_close
                    if close is not None and not p.structural:
                        p.best = p.side * max(p.side * p.best, p.side * close)
                    if not p.structural or p.partial:
                        p.trail()
                reason = ledger.open_risk(p, bar, i)
                if reason is not None:
                    if reason in ("stop", "liquidation"):
                        policy.stopped(symbol, p.side)
                    raw.pop(symbol, None)
                elif not bar.tradeable and target is not None and target.weight == 0:
                    delayed_exits[symbol] = target
            ledger.cap(bars, i, "open")
            ledger.apply_targets(raw, bars, i)
            raw = {}
            for symbol, p in list(ledger.pos.items()):
                bar = bars[symbol]
                reason = ledger.intrabar(p, bar, i)
                if reason is not None:
                    policy.stopped(symbol, p.side)
                    continue
                if p.structural and p.partial and bar.tradeable:
                    p.trail()  # active from the next bar; the just-closed range cannot hit this revision
                if isfinite(bar.mark_close):
                    p.mark = bar.mark_close
            ledger.cap(bars, i, "close")
            if i == n - 1:
                for p in list(ledger.pos.values()):
                    if not bars[p.symbol].tradeable:
                        raise ValueError("Missing terminal execution bar")
                    ledger.reduce(p, p.qty, bars[p.symbol].close, i, "end_of_development", "close")

        equity = ledger.equity()
        long = short = 0.0
        for p in ledger.pos.values():
            weight = p.qty * p.mark / equity
            p.weight_sum += weight
            p.observed_bars += 1
            if p.side > 0:
                long += weight
            else:
                short += weight
        peak = max(peak, long + short)
        curve[:, i] = equity, equity + ledger.friction, (long + short) * equity, long, short
        if current_event:
            cursor += 1
            if i < n - 1:
                raw = eligible_targets(policy.targets(int(tape.closes[i]), ledger.pos), ledger.pos, equity, ledger.counts)
        i += 1
    if not np.isclose(curve[0, -1], capital + sum(row["net_pnl_usdt"] for row in ledger.trades), atol=1e-7):
        raise AssertionError("Campaign P&L failed to reconcile")
    minimum = ledger.min_order if isfinite(ledger.min_order) else None
    return TrendReplay(capital, tape.times, *curve, ledger.trades, ledger.counts, peak, minimum, ledger.turnover,
                       dict(ledger.annual_turnover))
