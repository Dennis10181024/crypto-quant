"""Closed-bar indicators, funding features and fixed trend decisions."""
from dataclasses import dataclass
from math import sqrt

import numpy as np
import pandas as pd

from ..config import BAR_MS, FUND_MS, guard_timestamps
from ..strategy_snr import atr

T1_LS = "T1_Trend1D_LS"
T1_LO = "T1_Trend1D_LO"
T2_LS = "T2_Trend4H_LS"
T2_LO = "T2_Trend4H_LO"
TREND = (T1_LS, T1_LO, T2_LS, T2_LO)
DAY_MS = 96 * BAR_MS
DEADBAND = 0.12


@dataclass(frozen=True)
class Target:
    weight: float | None = None
    trail_gap: float | None = None
    trail_close: float | None = None
    structural_stop: float | None = None
    risk_atr: float | None = None
    rebalance_band: float = DEADBAND
    deadband_on_entry: bool = True


def daily_rollup(bars):
    guard_timestamps(bars.open_ms)
    guard_timestamps(bars.close_ms)
    opens = bars.open_ms.to_numpy()
    if np.any(np.diff(opens) <= 0) or np.any(opens % BAR_MS) or np.any(bars.close_ms != opens + BAR_MS - 1):
        raise ValueError("Invalid 15-minute UTC input")
    group = bars.groupby(opens // DAY_MS * DAY_MS, sort=True)
    result = group.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                       close=("close", "last"), volume=("volume", "sum"), count=("open", "count"))
    complete = result.pop("count").eq(96) & group[["open", "high", "low", "close", "volume"]].count().eq(96).all(axis=1)
    result.loc[~complete, ["open", "high", "low", "close", "volume"]] = np.nan
    result["available"] = complete
    result["close_ms"] = result.index + DAY_MS - 1
    guard_timestamps(result.close_ms)
    return result.rename_axis("open_ms").reset_index()


def funding_72h(funding, close_times):
    """Use nine scheduled settlements only after the reported source clock time."""
    schedule = funding.settlement_ms.to_numpy(dtype="int64")
    source = funding.source_ms.to_numpy(dtype="int64")
    rates = funding.funding_rate.to_numpy(dtype=float)
    prefix = np.r_[0.0, np.cumsum(rates)]
    end = np.searchsorted(source, close_times, side="right")
    start = np.searchsorted(schedule, close_times - 9 * FUND_MS, side="right")
    return np.where(end - start == 9, (prefix[end] - prefix[start]) * 365 / 3, np.nan)


def throttle(weight, rate, held_side, daily):
    if not np.isfinite(rate) or weight == 0:
        return weight if np.isfinite(rate) else 0.0
    if daily:
        side = 1 if weight > 0 else -1
        if side == held_side:
            return 0.5 * weight if (rate > 0.80 if side > 0 else rate < -0.60) else weight
        return 0.0 if (rate > 0.60 if side > 0 else rate < -0.40) else weight
    return 0.5 * weight if ((weight > 0 and rate > 0.60) or (weight < 0 and rate < -0.40)) else weight


def ema(close, span):
    return close.ewm(span=span, adjust=False, min_periods=span, ignore_na=True).mean()


def daily_features(bars, funding):
    close = bars.close
    return pd.DataFrame({
        "close_ms": bars.close_ms, "close": close, "atr": atr(bars, 14),
        "ema20": ema(close, 20), "ema60": ema(close, 60),
        "hi20": bars.high.shift().rolling(20).max(), "lo20": bars.low.shift().rolling(20).min(),
        "hi10": bars.high.shift().rolling(10).max(), "lo10": bars.low.shift().rolling(10).min(),
        "vol": np.log(close).diff().ewm(span=20, min_periods=20, adjust=False).std() * sqrt(365),
        "funding": funding_72h(funding, bars.close_ms.to_numpy()),
    })


def four_hour_features(bars, funding):
    close = bars.close
    volatility = np.log(close).diff().rolling(60).std() * sqrt(365 * 6)
    atr24 = atr(bars, 24)
    scores = [(ema(close, fast) - ema(close, slow)).div(atr24).clip(-2, 2) / 2
              for fast, slow in ((12, 36), (24, 72), (48, 144))]
    return pd.DataFrame({"close_ms": bars.close_ms, "close": close, "atr": atr24,
                         "score": sum(scores) / 3, "vol": volatility,
                         "funding": funding_72h(funding, bars.close_ms.to_numpy())})


def volatility_weight(side, vol):
    return min(0.50, 0.25 / max(vol, 0.15)) if side > 0 else -min(0.35, 0.20 / max(vol, 0.15))


def daily_target(row, held, short, guard=True):
    if not np.isfinite([row.close, row.atr, row.ema60, row.vol]).all():
        return Target()
    if held > 0:
        direction = 0 if row.close < row.lo10 or row.close < row.ema60 else 1
    elif held < 0:
        direction = 0 if row.close > row.hi10 or row.close > row.ema60 else -1
    else:
        long_breakout = row.close > row.hi20 and row.ema20 > row.ema60
        short_breakout = short and row.close < row.lo20 and row.ema20 < row.ema60
        direction = 1 if long_breakout else -1 if short_breakout else 0
    weight = volatility_weight(direction, row.vol) if direction else 0.0
    if guard and weight != 0.0:
        weight = throttle(weight, row.funding, held, daily=True) if np.isfinite(row.funding) else (None if held else 0.0)
    return Target(weight, 3.5 * row.atr, row.close, deadband_on_entry=False)


def four_hour_target(row, cooldown, short, guard=True):
    if not np.isfinite([row.close, row.atr, row.score, row.vol]).all():
        return Target(), cooldown
    if cooldown and cooldown * row.score < 0.25:
        cooldown = 0
    direction = 1 if row.score >= 0.25 else -1 if short and row.score <= -0.25 else 0
    weight = volatility_weight(direction, row.vol) * abs(row.score) if direction and direction != cooldown else 0.0
    if guard and weight != 0.0:
        weight = throttle(weight, row.funding, direction, daily=False) if np.isfinite(row.funding) else None
    return Target(weight, 4.0 * row.atr, row.close), cooldown


class TrendPolicy:
    def __init__(self, name, frames, guard=True):
        self.daily = name in (T1_LS, T1_LO)
        self.short = name in (T1_LS, T2_LS)
        self.rows = {symbol: {row.close_ms: row for row in frame.itertuples(index=False)}
                     for symbol, frame in frames.items()}
        self.cooldowns = {}
        self.guard = guard
        self.event_times = set().union(*(rows.keys() for rows in self.rows.values()))

    def stopped(self, symbol, direction):
        if not self.daily:
            self.cooldowns[symbol] = direction

    def targets(self, close_ms, positions):
        targets = {}
        for symbol, rows in self.rows.items():
            row = rows.get(close_ms)
            if row is None:
                continue
            held = positions[symbol].side if symbol in positions else 0
            if self.daily:
                target = daily_target(row, held, self.short, self.guard)
            else:
                target, self.cooldowns[symbol] = four_hour_target(row, self.cooldowns.get(symbol, 0), self.short, self.guard)
            targets[symbol] = target
        return targets
