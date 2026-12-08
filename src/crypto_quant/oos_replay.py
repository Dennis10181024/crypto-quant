"""Scoped Phase 2 execution of the frozen strategy and engine."""
from dataclasses import replace
from io import BytesIO
import json
from types import FunctionType

import numpy as np
import pandas as pd

from . import trend_engine
from .config import BAR_MS, ROOT, SYMBOLS, guard_timestamps
from .engine import Tape
from .oos_protocol import digest
from .strategies.trend_strategies import TrendPolicy, daily_features, daily_rollup, four_hour_features

WARM_START = pd.Timestamp("2024-01-01T00:00:00Z").value // 1_000_000
ARRAY_FIELDS = ("times", "equity", "gross_equity", "gross_notional", "long_weight", "short_weight")


def scoped(function, **overrides):
    """Bind a function's dependencies in a private namespace, preserving the frozen bytecode."""
    return FunctionType(function.__code__, {**function.__globals__, **overrides},
                        function.__name__, function.__defaults__, function.__closure__)


def load_warmup(path=ROOT / "data" / "processed"):
    expected = json.loads((path / "input_sha256.json").read_text(encoding="utf-8"))
    result = {}
    for symbol in SYMBOLS:
        result[symbol] = {}
        for kind in ("15m", "4h", "funding"):
            name = f"{symbol}_{kind}.parquet"
            blob = (path / name).read_bytes()
            if digest(blob) != expected[name]:
                raise ValueError(f"Verified 2024 warm-up hash mismatch for {name}")
            column = "settlement_ms" if kind == "funding" else "open_ms"
            frame = pd.read_parquet(BytesIO(blob), filters=[(column, ">=", WARM_START)])
            for field in ("open_ms", "close_ms", "source_ms", "settlement_ms"):
                if field in frame:
                    guard_timestamps(frame[field])
            result[symbol][kind] = frame.reset_index(drop=True)
    return result


def prepare_features(warmup, market, lock):
    def check(values):
        previous = values[values < lock.start_ms]
        if len(previous) and min(previous) < WARM_START:
            raise ValueError("Warm-up must use verified 2024 candles")
        guard_timestamps(previous)
        lock.check(values[values >= lock.start_ms])

    daily_scope = scoped(daily_rollup, guard_timestamps=check)
    daily, four = {}, {}
    for symbol, data in market.items():
        previous = warmup[symbol]
        candles = pd.concat([previous["15m"], data["15m"]], ignore_index=True)
        funding = pd.concat([previous["funding"], data["funding"]], ignore_index=True)
        higher = pd.concat([previous["4h"], data["4h"]], ignore_index=True)
        daily[symbol] = daily_features(daily_scope(candles), funding)
        four[symbol] = four_hour_features(higher, funding)
        for table in (daily, four):
            table[symbol] = table[symbol].loc[table[symbol].close_ms >= lock.start_ms - 1]
    return daily, four


def spot_data(market):
    return {symbol: {"15m": data["spot_15m"], "funding": data["funding"].iloc[:0]}
            for symbol, data in market.items()}


def seed_tape(tape, lock):
    """Add a no-execution timestamp so the last verified 2024 close can issue a directive."""
    lock.check(tape.times)
    lock.check(tape.closes)
    seed = object.__new__(Tape)
    seed.times = np.r_[lock.start_ms - BAR_MS, tape.times]
    seed.closes = np.r_[lock.start_ms - 1, tape.closes]
    seed.fields = {
        symbol: tuple(np.r_[False if index == 9 else 0.0 if index == 8 else np.nan, column]
                      for index, column in enumerate(columns))
        for symbol, columns in tape.fields.items()
    }
    return seed


class RecordingPolicy:
    def __init__(self, policy):
        self.policy = policy
        self.event_times = policy.event_times
        self.recorded = {}
        self.current = None

    def targets(self, now, positions):
        self.current = now
        return self.policy.targets(now, positions)

    def stopped(self, symbol, side):
        self.policy.stopped(symbol, side)

    def eligible(self, raw, positions, equity, counts):
        result = trend_engine.eligible_targets(raw, positions, equity, counts)
        if result:
            self.recorded[self.current] = result
        return result


class FixedDirectives:
    def __init__(self, targets):
        self.directives = targets
        self.event_times = set(targets)

    def targets(self, now, positions):
        return self.directives[now]

    def stopped(self, symbol, side):
        pass


def spot_ledger(fee):
    class SpotLedger(trend_engine.Ledger):
        transact = scoped(trend_engine.Ledger.transact, TAKER=fee)
        apply_targets = scoped(trend_engine.Ledger.apply_targets, TAKER=fee,
                               stress_unit=scoped(trend_engine.stress_unit, TAKER=fee))

    return SpotLedger


def simulate(lock, tape, policy, capital, slippage, maintenance, *, seeded=False, spot_fee=None):
    def check(values):
        offset = 0
        if seeded:
            first = int(values[0])
            if first not in (lock.start_ms - BAR_MS, lock.start_ms - 1):
                raise ValueError("Only the final 2024 clock tick may precede OOS trading")
            offset = 1
        lock.check(values[offset:])

    bindings = {"guard_timestamps": check}
    if isinstance(policy, RecordingPolicy):
        bindings["eligible_targets"] = policy.eligible
    if spot_fee is not None:
        # Skip new deadband decisions in the execution diagnostic. The frozen primary already emitted these targets.
        bindings["eligible_targets"] = lambda raw, positions, equity, counts: raw
        bindings["Ledger"] = spot_ledger(spot_fee)
        maintenance = -float("inf")  # Unborrowed spot has no liquidation threshold.
    run = scoped(trend_engine.simulate_targets, **bindings)(tape, policy, capital, slippage, maintenance)
    if not seeded:
        return run
    first = lock.start_ms
    if any(trade["fill_ms"] < first or trade["exit_ms"] < first for trade in run.trades):
        raise AssertionError("Warm-up must not contain trades")
    for trade in run.trades:
        trade["open_idx"] -= 1
        trade["close_idx"] -= 1
    return replace(run, **{field: getattr(run, field)[1:] for field in ARRAY_FIELDS})


def make_policy(name, daily, four):
    return TrendPolicy(name, daily if name.startswith("T1") else four)
