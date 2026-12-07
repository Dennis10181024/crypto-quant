"""Deterministic point-in-time trend, SNR geometry and candidate features."""
from collections import Counter
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import FUND_MS
from .snr_structure import LevelBook, classic_price, confirmed_pivots

SESSIONS = ("Asia", "London", "US Open", "Late Night")
SEQUENCE_FIELDS = ("log_open_prev_close", "log_high_prev_close", "log_low_prev_close",
                   "log_close_prev_close", "log_rel_volume", "body_over_atr", "range_over_atr", "atr_pct")


def atr(bars, length):
    prior = bars.close.shift()
    true_range = pd.concat([bars.high - bars.low, (bars.high - prior).abs(), (bars.low - prior).abs()], axis=1).max(axis=1)
    return true_range.ewm(alpha=1 / length, min_periods=length, adjust=False, ignore_na=True).mean().where(bars.close.notna())


def session(hour):
    return SESSIONS[np.searchsorted([8, 13, 21], hour, side="right")]


def funding_annualized(funding, closes):
    """Use only rates whose published source time has elapsed, in the last 24h."""
    grid = funding.settlement_ms.to_numpy()
    source = funding.source_ms.to_numpy()
    prefix = np.r_[0.0, np.cumsum(funding.funding_rate.to_numpy())]
    left = np.searchsorted(grid, closes - 3 * FUND_MS, side="right")
    right = np.searchsorted(source, closes, side="right")
    return np.where(right - left == 3, (prefix[right] - prefix[left]) * 365, np.nan)


@dataclass(frozen=True)
class Setup:
    setup_id: str
    symbol: str
    signal_idx: int
    signal_ms: int
    side: int
    entry: float
    stop: float
    extreme: float
    atr: float
    macro_eligible: bool

    @property
    def risk(self):
        return abs(self.entry - self.stop)


@dataclass
class Candidates:
    setups: list
    features: list
    sequences: list
    counts: Counter
    level_events: list | None


def _breaks(side, price, previous, level, buffer):
    return side * (previous - level) <= buffer < side * (price - level)


def _sequence_source(bars, atr15, rel_volume):
    prior = bars.close.shift()
    values = np.column_stack([
        *[np.log(bars[name] / prior) for name in ("open", "high", "low", "close")],
        np.log(rel_volume.where(rel_volume > 0)),
        (bars.close - bars.open) / atr15,
        (bars.high - bars.low) / atr15,
        atr15 / bars.close,
    ])
    return values


def _trend(four, funding, config):
    ema50 = four.close.ewm(span=50, adjust=False, min_periods=50, ignore_na=True).mean()
    ema200 = four.close.ewm(span=200, adjust=False, min_periods=200, ignore_na=True).mean()
    bull = (four.close > ema50) & (ema50 > ema200)
    bear = (four.close < ema50) & (ema50 < ema200)
    direction = np.select([bull, bear], [1, -1], default=0)
    funding4 = funding_annualized(funding, four.close_ms.to_numpy())
    bias = np.where(((direction == 1) & (funding4 <= config.funding_long_max))
                    | ((direction == -1) & (funding4 >= config.funding_short_min)), direction, 0)
    return direction, bias, funding4


def generate(symbol, data, config, audit=False):
    bars, hour, four, funding = (data[key] for key in ("15m", "1h", "4h", "funding"))
    open15, high15, low15, close15 = (bars[field].to_numpy() for field in ("open", "high", "low", "close"))
    open1, high1, low1, close1 = (hour[field].to_numpy() for field in ("open", "high", "low", "close"))
    atr15 = atr(bars, config.atr_length).to_numpy()
    atr1 = atr(hour, config.atr_length).to_numpy()
    close_times = bars.close_ms.to_numpy()
    hour_times = hour.close_ms.to_numpy()
    hour_index = np.searchsorted(hour_times, close_times, side="right") - 1
    four_index = np.searchsorted(four.close_ms, close_times, side="right") - 1
    trend, bias, funding4 = _trend(four, funding, config)
    funding15 = funding_annualized(funding, close_times)
    relative_volume = bars.volume / bars.volume.shift().rolling(20, min_periods=20).mean()
    tensor = _sequence_source(bars, atr15, relative_volume)
    volume_ratio = relative_volume.to_numpy()
    pivots15 = confirmed_pivots(high15, low15, config.pivot_15m)
    pivots1 = confirmed_pivots(high1, low1, config.pivot_1h)
    latest = {}
    broken = set()
    book = LevelBook(audit)
    setups, features, sequences, counts = [], [], [], Counter()

    for i, close in enumerate(close15):
        if np.isfinite(close):
            book.observe(i, low15[i], high15[i])
        hour_i = hour_index[i]
        if hour_i >= 0 and close_times[i] == hour_times[hour_i] and np.isfinite(atr1[hour_i]):
            for pivot in pivots1.get(hour_i, ()):
                price = classic_price(pivot, open1, close1)
                if price is not None:
                    book.add(i, price, config.zone_half_atr * atr1[hour_i], pivot.side, "CL", "1h")

        for pivot in pivots15.get(i, ()):
            previous = latest.get(pivot.side)
            if previous is not None:
                broken.discard((pivot.side, previous.index))
            latest[pivot.side] = pivot
            price = classic_price(pivot, open15, close15)
            if price is not None and np.isfinite(atr15[i]):
                book.add(i, price, config.zone_half_atr * atr15[i], pivot.side, "CL", "15m")

        body = close - open15[i]
        if i == 0 or not np.isfinite(atr15[i]) or not abs(body) >= config.impulse_atr * atr15[i]:
            continue
        side = 1 if body > 0 else -1
        crossed, origin = latest.get(-side), latest.get(side)
        if crossed is None or (crossed.side, crossed.index) in broken:
            continue
        if not _breaks(side, close, close15[i - 1], crossed.price, config.breakout_atr * atr15[i]):
            continue
        broken.add((crossed.side, crossed.index))
        counts["strong_bos"] += 1
        book.add(i, crossed.price, config.zone_half_atr * atr15[i], side, "BO", "15m")

        extreme = high15[i] if side == 1 else low15[i]
        if origin is None or side * (extreme - origin.price) <= 0:
            counts["no_leg"] += 1
            continue
        leg = extreme - origin.price
        middle, deep = extreme - 0.5 * leg, extreme - config.retracement_max * leg
        edge = np.nextafter(middle, deep)
        level = book.nearest_fresh(side, min(deep, edge), max(deep, edge))
        if level is None:
            counts["no_fresh_retracement_level"] += 1
            continue
        entry = level.price
        outer = book.outer_hourly(side, entry)
        if outer is None and side * (entry - origin.price) <= 0:
            counts["no_outer_stop"] += 1
            continue
        stop = (outer.price - side * outer.half_width if outer is not None
                else origin.price - side * config.outer_atr * atr15[i])
        risk = side * (entry - stop)
        if not config.min_stop <= risk / entry <= config.max_stop:
            counts["stop_outside_bounds"] += 1
            continue
        planned_rr = side * (extreme - entry) / risk
        if planned_rr < config.min_rr:
            counts["rr_below_minimum"] += 1
            continue

        sequence = tensor[i - 29:i + 1]
        if sequence.shape != (30, 8) or not np.isfinite(sequence).all() or hour_i < 0 or not np.isfinite(atr1[hour_i]):
            counts["insufficient_feature_history"] += 1
            continue
        four_i = four_index[i]
        funding_at_four = funding4[four_i] if four_i >= 0 else np.nan
        funding_limit_ok = (funding_at_four <= config.funding_long_max if side == 1
                            else funding_at_four >= config.funding_short_min)
        macro_eligible = bool(four_i >= 0 and bias[four_i] == side)
        counts["geometry_eligible"] += 1
        counts["macro_eligible"] += macro_eligible
        counts["intraday_eligible"] += bool(funding_limit_ok)

        signal = int(close_times[i])
        setup = Setup(f"{symbol}-{signal}-{'L' if side == 1 else 'S'}", symbol, i, signal,
                      side, float(entry), float(stop), float(extreme), float(atr15[i]), macro_eligible)
        timestamp = pd.Timestamp(signal, unit="ms", tz="UTC")
        setups.append(setup)
        features.append({
            "setup_id": setup.setup_id, "symbol": symbol, "signal_time_utc": timestamp,
            "side": "long" if side == 1 else "short",
            "macro_eligible": macro_eligible, "intraday_eligible": bool(funding_limit_ok),
            "trend_4h": int(trend[four_i]) if four_i >= 0 else 0,
            "trend_aligned": bool(four_i >= 0 and trend[four_i] == side),
            "atr_15m_pct": atr15[i] / close, "atr_1h_pct": atr1[hour_i] / close1[hour_i],
            "impulse_body_atr": abs(body) / atr15[i], "retracement_ratio": (extreme - entry) / leg,
            "level_type": level.kind, "level_timeframe": level.timeframe, "level_age_bars": i - level.created_idx,
            "stop_source": "1h_CL" if outer is not None else "15m_swing",
            "sl_distance_pct": risk / entry, "planned_rr": planned_rr,
            "funding_24h_annualized": funding15[i], "funding_at_4h_close_annualized": funding_at_four,
            "utc_hour": timestamp.hour, "session": session(timestamp.hour), "is_weekend": timestamp.dayofweek >= 5,
            "relative_volume": volume_ratio[i], "entry_price": entry, "stop_price": stop,
            "impulse_start_price": origin.price, "impulse_extreme_price": extreme,
        })
        sequences.append(sequence.astype(np.float32))
    return Candidates(setups, features, sequences, counts, book.events)
