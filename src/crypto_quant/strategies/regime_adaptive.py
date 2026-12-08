"""Route closed four-hour targets through the last confirmed daily regime."""
from dataclasses import replace

import numpy as np
import pandas as pd

from ..config import BAR_MS, guard_timestamps
from ..regime_detector import Regime, rsi14
from .trend_strategies import Target, four_hour_features, four_hour_target

R1 = "R1_Regime_BullBear_FlatSideways"
R2 = "R2_Regime_ThreeState_Full"
R3 = "R3_Regime_ThreeState_LongMR"
VARIANTS = (R1, R2, R3)
FOUR_HOUR_MS = BAR_MS * 16


def prepare_four_hour(market, daily):
    result = {}
    for symbol, data in market.items():
        hour = data["4h"]
        guard_timestamps(hour.close_ms)
        raw = four_hour_features(hour, data["funding"])
        close = hour.close
        average = close.rolling(20).mean()
        deviation = close.rolling(20).std()
        raw["sma20"] = average
        raw["std20"] = deviation
        raw["z"] = (close - average) / deviation.clip(lower=1e-12)
        raw["rsi"] = rsi14(close)
        aligned = pd.merge_asof(raw, daily[symbol][["close_ms", "adx", "range_safe", "regime"]],
                                on="close_ms", direction="backward")
        aligned["regime"] = aligned.regime.fillna(Regime.SIDEWAYS).astype("int8")
        aligned["range_safe"] = aligned.range_safe.eq(True)
        result[symbol] = aligned
    return result


def mr_entry(row, allow_short):
    if not row.range_safe or not np.isfinite([row.z, row.rsi, row.atr, row.vol, row.funding]).all():
        return None
    vol = max(row.vol, 0.15)
    if row.z <= -2 and row.rsi <= 32 and row.funding <= 0.60:
        return Target(weight=min(0.30, 0.15 / vol), trail_gap=2.5 * row.atr, rebalance_band=0.0)
    if allow_short and row.z >= 2 and row.rsi >= 68 and row.funding >= -0.40:
        return Target(weight=-min(0.25, 0.12 / vol), trail_gap=2.5 * row.atr, rebalance_band=0.0)
    return None


class RegimePolicy:
    def __init__(self, name, rows, opens):
        if name not in VARIANTS:
            raise ValueError(f"Unsupported Phase 1.6 variant {name}")
        self.name = name
        self.rows = rows
        self.opens = opens
        relevant = (times for times in rows.values())
        self.event_times = set().union(*(times.keys() for times in relevant))
        self.cooldowns = {}
        self.entry_modes = {}
        self.exit_causes = {}

    def entered(self, symbol, regime):
        self.entry_modes[symbol] = Regime(regime)

    def stopped(self, symbol, direction):
        if self.entry_modes.get(symbol) in (Regime.BULL, Regime.BEAR):
            self.cooldowns[symbol] = direction

    def exit(self, symbol, close_ms, reason):
        self.exit_causes[symbol] = (close_ms + 1, reason)
        return Target(weight=0.0)

    def targets(self, close_ms, positions):
        result = {}
        for symbol, rows in self.rows.items():
            row = rows.get(close_ms)
            if row is None:
                continue
            available, cooldown = four_hour_target(row, self.cooldowns.get(symbol, 0), short=True)
            self.cooldowns[symbol] = cooldown
            held = positions.get(symbol)
            if held is not None:
                mode = self.entry_modes[symbol]
                if mode != row.regime or (mode == Regime.SIDEWAYS and row.adx >= 26):
                    reason = "mr_kill" if mode == Regime.SIDEWAYS else "regime_exit"
                    result[symbol] = self.exit(symbol, close_ms, reason)
                    continue
                if mode == Regime.SIDEWAYS:
                    if close_ms + 1 >= self.opens[held.opened] + 24 * FOUR_HOUR_MS:
                        result[symbol] = self.exit(symbol, close_ms, "mr_time_stop")
                    elif (held.side == 1 and row.z >= -0.25) or (held.side == -1 and row.z <= 0.25):
                        result[symbol] = self.exit(symbol, close_ms, "mr_target")
                    continue  # A live range position never adds, resizes, or trails.
            if row.regime == Regime.SIDEWAYS:
                if self.name != R1:
                    target = mr_entry(row, allow_short=self.name == R2)
                    if target is not None:
                        result[symbol] = target
                continue

            sign = 1 if row.regime == Regime.BULL else -1
            if available.weight is not None and sign * available.weight < 0:
                available = Target(weight=0.0)
            elif row.regime == Regime.BEAR and available.trail_gap is not None:
                available = replace(available, trail_gap=3.0 * row.atr)
            result[symbol] = available
        return result


def rows_by_close(frames):
    return {symbol: {row.close_ms: row for row in frame.itertuples(index=False)}
            for symbol, frame in frames.items()}
