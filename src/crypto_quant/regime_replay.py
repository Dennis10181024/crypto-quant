"""Observe the frozen execution engine and reset cash for independent cold starts."""
from dataclasses import replace
from types import FunctionType

import numpy as np
import pandas as pd

from .config import guard_range
from .engine import Tape
from .strategies.regime_adaptive import RegimePolicy
from . import trend_engine


CURVES = ("times", "equity", "gross_equity", "gross_notional", "long_weight", "short_weight")


def select_window(tape, start, end, *, signal_warmup=False):
    lo_stamp, hi_stamp = guard_range(start, end - pd.Timedelta(milliseconds=1))
    left, right = np.searchsorted(tape.times, [lo_stamp.value // 1_000_000, hi_stamp.value // 1_000_000 + 1])
    if left >= right or int(tape.times[left]) != lo_stamp.value // 1_000_000:
        raise ValueError("Cold-start window is outside the verified tape")
    if int(tape.closes[right - 1]) != hi_stamp.value // 1_000_000:
        raise ValueError("Cold-start window is missing its terminal bar")
    seeded = bool(signal_warmup and left)
    view = object.__new__(Tape)
    view.times = tape.times[left - int(seeded):right]
    view.closes = tape.closes[left - int(seeded):right]
    view.fields = {}
    for symbol, fields in tape.fields.items():
        if seeded:
            view.fields[symbol] = tuple(np.r_[False if k == 9 else 0 if k == 8 else np.nan, item[left:right]]
                                        for k, item in enumerate(fields))
        else:
            view.fields[symbol] = tuple(item[left:right] for item in fields)
    return view, seeded


class Audit:
    def __init__(self, symbols, length, capital):
        self.index = {symbol: i for i, symbol in enumerate(symbols)}
        self.wealth = np.full((len(self.index), length), np.nan)
        self.weights = np.zeros_like(self.wealth)
        self.funding = np.zeros_like(self.wealth)
        self.balance = np.zeros(len(self.index))
        self.pending_funding = np.zeros_like(self.balance)
        self.capital = capital

    def mark(self, idx, positions):
        self.wealth[:, idx] = self.balance
        for symbol, position in positions.items():
            i = self.index[symbol]
            self.wealth[i, idx] += position.side * position.qty * (position.mark - position.basis)
        equity = self.capital + self.wealth[:, idx].sum()
        for symbol, position in positions.items():
            self.weights[self.index[symbol], idx] = position.side * position.qty * position.mark / equity

    def finish(self, replay):
        marks = pd.DataFrame(self.wealth.T).ffill().fillna(0).to_numpy().T
        values = np.c_[np.zeros(len(self.index)), marks]
        if not np.allclose(self.capital + marks.sum(axis=0), replay.equity, atol=1e-7, rtol=1e-11):
            raise AssertionError("Per-symbol marked PnL did not reconcile to the portfolio")
        if not np.allclose(np.abs(self.weights).sum(axis=0), replay.long_weight + replay.short_weight, rtol=1e-11):
            raise AssertionError("Per-symbol exposure did not reconcile to the portfolio")
        return {symbol: (np.diff(values[i]), self.funding[i], self.weights[i]) for symbol, i in self.index.items()}


def replay(tape, policy, config, *, capital=None, slippage=0.0010, regime_at_open=None, audited=False, seeded=False):
    routed = isinstance(policy, RegimePolicy)
    if routed and regime_at_open is None:
        raise ValueError("Routed entries need the effective daily label at the fill open")
    capital = config.capital if capital is None else capital
    audit = Audit(tape.fields, len(tape.times), capital) if audited else None

    class ObservedLedger(trend_engine.Ledger):
        def add(self, symbol, side, quantity, bar, target, idx):
            previous = self.pos.get(symbol)
            old_cost = previous.fees + previous.slippage if previous is not None else 0.0
            super().add(symbol, side, quantity, bar, target, idx)
            if previous is None and routed:
                policy.entered(symbol, regime_at_open[symbol][idx])
            if audit is not None:
                held = self.pos[symbol]
                audit.balance[audit.index[symbol]] += old_cost - held.fees - held.slippage

        def reduce(self, position, quantity, ref, idx, reason, phase, discretionary=False):
            symbol = position.symbol
            if routed and reason == "signal_exit" and symbol in policy.exit_causes:
                decided, cause = policy.exit_causes.pop(symbol)
                if decided <= self.times[idx]:
                    reason = cause
            old = position.gross - position.fees - position.slippage + position.insurance
            super().reduce(position, quantity, ref, idx, reason, phase, discretionary)
            if routed and position.qty == 0:
                policy.exit_causes.pop(symbol, None)
            if audit is not None:
                change = position.gross - position.fees - position.slippage + position.insurance - old
                audit.balance[audit.index[symbol]] += change
                if reason == "end_of_development":
                    audit.weights[audit.index[symbol], idx] = 0.0
                    audit.mark(idx, self.pos)

        def apply_funding(self, position, rate):
            current = position.funding
            super().apply_funding(position, rate)
            if audit is not None and rate:
                i = audit.index[position.symbol]
                audit.balance[i] += position.funding - current
                audit.pending_funding[i] += position.funding - current

        def cap(self, bars, idx, phase):
            super().cap(bars, idx, phase)
            if audit is not None:
                if phase == "open":
                    audit.funding[:, idx] = audit.pending_funding
                    audit.pending_funding[:] = 0.0
                else:
                    audit.mark(idx, self.pos)

    execute = trend_engine.simulate_targets
    if routed or audited:
        execute = FunctionType(execute.__code__, {**execute.__globals__, "Ledger": ObservedLedger},
                               execute.__name__, execute.__defaults__, execute.__closure__)
    result = execute(tape, policy, capital, slippage, config.maintenance_margin)
    observed = audit.finish(result) if audit is not None else None
    if not seeded:
        return result, observed
    if result.equity[0] != capital or any(t["open_idx"] <= 0 or t["close_idx"] <= 0 for t in result.trades):
        raise AssertionError("The warm-up bar must contain cash with no fills")
    for trade in result.trades:
        trade["open_idx"] -= 1
        trade["close_idx"] -= 1
    if observed is not None:
        observed = {symbol: tuple(values[1:] for values in arrays) for symbol, arrays in observed.items()}
    return replace(result, **{key: getattr(result, key)[1:] for key in CURVES}), observed


def btc_benchmark_attribution(tape, run, *, spot=False):
    if spot:
        funding = np.zeros(len(tape.times))
    else:
        _, _, _, _, mark_open, _, _, mark_close, rate, _, _ = tape.fields["BTCUSDT"]
        price = pd.Series(mark_close).ffill().to_numpy()
        qty_close = run.gross_notional / price
        before = np.r_[0, qty_close[:-1]]
        funding = np.where(rate != 0, -before * mark_open * rate, 0.0)
    weight = np.minimum(run.gross_notional / run.equity, 1.0)
    return {"BTCUSDT": (np.diff(np.r_[run.capital, run.equity]), funding, weight)}
