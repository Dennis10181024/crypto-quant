"""Closed UTC daily features and deterministic trend/range hysteresis."""
from enum import IntEnum

import numpy as np
import pandas as pd

from .config import guard_timestamps
from .strategies.trend_strategies import daily_rollup, ema


class Regime(IntEnum):
    SIDEWAYS = 0
    BULL = 1
    BEAR = 2


REPORT_STATES = (Regime.BULL, Regime.BEAR, Regime.SIDEWAYS)


def wilder(series, length=14):
    """Seed from the first complete simple mean, then apply Wilder's recursion."""
    values = series.to_numpy(dtype=float)
    result = np.full(len(values), np.nan)
    seen, seed, average = 0, 0.0, np.nan
    for index, value in enumerate(values):
        if not np.isfinite(value):
            seen, seed, average = 0, 0.0, np.nan
            continue
        if seen < length:
            seen += 1
            seed += value
            if seen == length:
                average = seed / length
        else:
            average = ((length - 1) * average + value) / length
        result[index] = average
    return pd.Series(result, index=series.index)


def true_range(bars):
    previous = bars.close.shift()
    return pd.concat([bars.high - bars.low, (bars.high - previous).abs(), (bars.low - previous).abs()],
                     axis=1).max(axis=1).where(bars.close.notna())


def adx14(bars, tr):
    advancing = bars.high.diff()
    declining = -bars.low.diff()
    valid = advancing.notna() & declining.notna()
    up = advancing.where((advancing > declining) & (advancing > 0), 0).where(valid)
    down = declining.where((declining > advancing) & (declining > 0), 0).where(valid)
    smoothed = wilder(tr.where(valid))
    plus, minus = wilder(up) / smoothed.clip(lower=1e-12), wilder(down) / smoothed.clip(lower=1e-12)
    dx = 100 * (plus - minus).abs() / (plus + minus).clip(lower=1e-12)
    return wilder(dx).clip(0, 100)


def rsi14(close):
    movement = close.diff()
    gain, loss = wilder(movement.clip(lower=0)), wilder(-movement.clip(upper=0))
    magnitude = gain + loss
    return (100 * gain / magnitude).mask(magnitude.eq(0), 50)


def classify(frame):
    """Track consecutive evidence at the close. Exit and qualified reversal may coincide."""
    close = frame.close
    medium, slow = frame.ema50, frame.ema100
    below = close.lt(slow).to_numpy()
    above = close.gt(slow).to_numpy()
    clean = frame.adx.ge(22) | frame.chop.le(52)
    bull = (close.gt(slow) & medium.gt(slow) & clean).to_numpy()
    bear = (close.lt(slow) & medium.lt(slow) & clean).to_numpy()
    weak = (frame.adx.lt(18) & frame.chop.gt(58)).to_numpy()
    down_cross, up_cross = medium.lt(slow).to_numpy(), medium.gt(slow).to_numpy()
    daily_states = np.empty(len(frame), dtype=np.int8)
    active = Regime.SIDEWAYS
    for i in range(len(frame)):
        if active == Regime.BULL and (down_cross[i] or weak[i] or (i and below[i - 1] and below[i])):
            active = Regime.SIDEWAYS
        elif active == Regime.BEAR and (up_cross[i] or weak[i] or (i and above[i - 1] and above[i])):
            active = Regime.SIDEWAYS
        if active == Regime.SIDEWAYS and i:
            if bull[i - 1] and bull[i]:
                active = Regime.BULL
            elif bear[i - 1] and bear[i]:
                active = Regime.BEAR
        daily_states[i] = active
    return daily_states


def daily_regimes(bars):
    """Accept only complete daily input in the development window."""
    guard_timestamps(bars.close_ms)
    tr = true_range(bars)
    span = (bars.high.rolling(14).max() - bars.low.rolling(14).min()).clip(lower=1e-12)
    chop = (100 * np.log10((tr.rolling(14).sum() / span).clip(lower=1)) / np.log10(14)).clip(0, 100)
    result = pd.DataFrame({"close_ms": bars.close_ms, "close": bars.close,
                           "ema50": ema(bars.close, 50), "ema100": ema(bars.close, 100),
                           "atr": wilder(tr), "adx": adx14(bars, tr), "chop": chop})
    result["regime"] = classify(result)
    result["range_safe"] = (result.regime.eq(Regime.SIDEWAYS) & result.adx.lt(22) & result.chop.gt(50))
    return result


def open_regime(daily, opens):
    """A label decided by a daily close becomes available at the next open."""
    indexes = np.searchsorted(daily.close_ms.to_numpy(), opens, side="left") - 1
    states = daily.regime.to_numpy()
    result = np.full(len(opens), Regime.SIDEWAYS, dtype=np.int8)
    ready = indexes >= 0
    result[ready] = states[indexes[ready]]
    return result


def prepare_daily(market):
    days = {symbol: daily_rollup(data["15m"]) for symbol, data in market.items()}
    if any(not frame.available.all() for frame in days.values()):
        raise ValueError("Phase 1.6 requires complete UTC trade days")
    return {symbol: daily_regimes(frame) for symbol, frame in days.items()}
