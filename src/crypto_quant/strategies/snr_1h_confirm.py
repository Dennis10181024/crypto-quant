"""Causal hourly SNR rejection setups with a closed four-hour trend guard."""
from collections import Counter
from dataclasses import dataclass

import numpy as np

from ..snr_structure import classic_price, confirmed_pivots
from ..strategy_snr import atr, funding_annualized
from .trend_strategies import Target, ema

T3 = "T3_SNR1H_Confirm"


@dataclass
class Zone:
    price: float
    width: float
    side: int
    protected_through: int

    def touches(self, low, high):
        return low <= self.price + self.width and high >= self.price - self.width


def rejection(side, opening, high, low, close):
    width = high - low
    distance = close - low if side == 1 else high - close
    return width > 0 and side * (close - opening) > 0 and distance / width >= 0.60


def hourly_setups(data):
    hour, four, funding = (data[k] for k in ("1h", "4h", "funding"))
    times = hour.close_ms.to_numpy()
    opening, high, low, close = (hour[k].to_numpy() for k in ("open", "high", "low", "close"))
    atrs = atr(hour, 14).to_numpy()
    pivot_events = confirmed_pivots(high, low, 2)
    ema50, ema200 = ema(four.close, 50), ema(four.close, 200)
    rate = funding_annualized(funding, four.close_ms.to_numpy())
    trend = np.select([(four.close > ema50) & (ema50 > ema200) & (rate <= 0.60),
                       (four.close < ema50) & (ema50 < ema200) & (rate >= -0.40)], [1, -1], default=0)
    indices = np.searchsorted(four.close_ms.to_numpy(), times, side="right") - 1
    latest = {}
    swings = {1: [], -1: []}
    broken = set()
    active = []
    watched = []
    result = {}
    counts = Counter()

    for i, price in enumerate(close):
        if not np.isfinite(price) or not np.isfinite(atrs[i]):
            continue
        for pivot in pivot_events.get(i, ()):
            latest[pivot.side] = pivot
            swings[pivot.side].append(pivot.price)
            seam = classic_price(pivot, opening, close)
            if seam is not None:
                active.append(Zone(seam, 0.25 * atrs[i], pivot.side, i))
        # Look up the most recent confirmed swing, even when the opposing swing just confirmed.
        body = price - opening[i]
        side = 1 if body > 0 else -1
        boundary, origin = latest.get(-side), latest.get(side)
        if (i > 0 and boundary is not None and origin is not None and (side, boundary.index) not in broken
                and abs(body) >= 1.2 * atrs[i]
                and side * (close[i - 1] - boundary.price) <= 0.05 * atrs[i] < side * (price - boundary.price)):
            broken.add((side, boundary.index))
            counts["strong_bos"] += 1
            active.append(Zone(boundary.price, 0.25 * atrs[i], side, i + 1))
            tip = high[i] if side > 0 else low[i]
            leg = tip - origin.price
            if side * leg > 0:
                watched = [zone for zone in active if zone.side == side and 0.25 <= (tip - zone.price) / leg <= 0.70]
                for zone in watched:
                    zone.protected_through = max(zone.protected_through, i + 1)
                counts["bos_with_zone"] += bool(watched)

        touched = [zone for zone in watched if i > zone.protected_through and zone.touches(low[i], high[i])]
        touched.sort(key=lambda zone: abs(zone.price - price))
        for zone in touched:
            counts["zone_retests"] += 1
            direction = zone.side
            if (indices[i] < 0 or trend[indices[i]] != direction
                    or not rejection(direction, opening[i], high[i], low[i], price)):
                continue
            edge = zone.price - direction * zone.width
            outer = [p for p in swings[direction] if direction * (edge - p) >= 0]
            anchor = (max(outer) if direction == 1 else min(outer)) if outer else edge
            stop = anchor - direction * 0.5 * atrs[i]
            distance = direction * (price - stop)
            if 1.2 * atrs[i] <= distance <= 4.5 * atrs[i]:
                result[int(times[i])] = Target(weight=float(direction), structural_stop=float(stop), risk_atr=float(atrs[i]))
                counts["confirmed_entries"] += 1
                break
            counts["structure_outside_atr_bounds"] += 1
        active = [zone for zone in active if i <= zone.protected_through or not zone.touches(low[i], high[i])]
        watched = [zone for zone in watched if i <= zone.protected_through or not zone.touches(low[i], high[i])]
    return result, dict(zip(times.tolist(), atrs.tolist())), counts


class SNRPolicy:
    def __init__(self, inputs):
        self.data = inputs
        self.event_times = set().union(*(atr_by_time.keys() for _, atr_by_time, _ in inputs.values()))

    def stopped(self, symbol, direction):
        pass

    def targets(self, close_ms, positions):
        result = {}
        for symbol, (entries, atr_by_time, _) in self.data.items():
            position = positions.get(symbol)
            value = atr_by_time.get(close_ms, np.nan)
            if position is None and close_ms in entries:
                result[symbol] = entries[close_ms]
            elif position is not None and np.isfinite(value):
                result[symbol] = Target(trail_gap=2.5 * value)
        return result
