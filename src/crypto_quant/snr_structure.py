"""Structure lifecycle evaluated exclusively at closed bars."""
from bisect import bisect_left, bisect_right, insort
from dataclasses import dataclass

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


@dataclass(frozen=True)
class Pivot:
    index: int
    confirm_idx: int
    side: int  # +1 support / swing low, -1 resistance / swing high
    price: float


def confirmed_pivots(high, low, k):
    """Map each confirmation bar to pivots with strict extrema and no tie-breaking bias."""
    if k < 1:
        raise ValueError("Pivot confirmation requires at least one right-hand bar")
    result = {}
    for side, values in ((1, low), (-1, high)):
        values = np.asarray(values, dtype=float) * side
        if len(values) < 2 * k + 1:
            continue
        windows = sliding_window_view(values, 2 * k + 1)
        ok = (windows[:, k, None] < windows[:, :k]).all(axis=1)
        ok &= (windows[:, k, None] < windows[:, k + 1:]).all(axis=1)
        for start in np.flatnonzero(ok):
            middle, confirmed = int(start + k), int(start + 2 * k)
            result.setdefault(confirmed, []).append(Pivot(middle, confirmed, side, float(values[middle] * side)))
    return result


@dataclass
class Level:
    token: int
    price: float
    half_width: float
    side: int
    kind: str
    timeframe: str
    created_idx: int
    stale_idx: int | None = None

    @property
    def fresh(self):
        return self.stale_idx is None

    def observe(self, idx, low, high):
        if self.fresh and idx > self.created_idx and low <= self.price + self.half_width and high >= self.price - self.half_width:
            self.stale_idx = idx
            return True
        return False


class LevelBook:
    def __init__(self, audit=False):
        self.levels = []
        self.active = {1: [], -1: []}
        self.hourly = {1: [], -1: []}
        self.max_half_width = 0.0
        self.events = [] if audit else None

    def add(self, idx, price, width, side, kind, timeframe):
        token = len(self.levels)
        self.levels.append(Level(token, price, width, side, kind, timeframe, idx))
        self.max_half_width = max(self.max_half_width, width)
        insort(self.active[side], (price, token))
        if timeframe == "1h":
            insort(self.hourly[side], (price, token))
        if self.events is not None:
            self.events.append((idx, "created", token, price, side, kind, timeframe))

    def observe(self, idx, low, high):
        for nodes in self.active.values():
            start = bisect_left(nodes, (low - self.max_half_width, -1))
            end = bisect_right(nodes, (high + self.max_half_width, float("inf")))
            if start == end:
                continue
            keep = []
            for price, token in nodes[start:end]:
                if self.levels[token].observe(idx, low, high):
                    if self.events is not None:
                        self.events.append((idx, "stale", token))
                else:
                    keep.append((price, token))
            nodes[start:end] = keep

    def nearest_fresh(self, side, low, high):
        nodes = self.active[side]
        start = bisect_left(nodes, (low, -1))
        end = bisect_right(nodes, (high, float("inf")))
        if start == end:
            return None
        return self.levels[nodes[end - 1 if side == 1 else start][1]]

    def outer_hourly(self, side, entry):
        nodes = self.hourly[side]
        if side == 1:
            index = bisect_left(nodes, (entry, -1)) - 1
        else:
            index = bisect_right(nodes, (entry, float("inf")))
        if 0 <= index < len(nodes):
            return self.levels[nodes[index][1]]
        return None


def classic_price(pivot, opening, closing):
    """Find the opposite-color pair straddling the pivot and use its body seam."""
    for left in (pivot.index, pivot.index - 1):
        right = left + 1
        if (closing[left] - opening[left]) * pivot.side < 0 < (closing[right] - opening[right]) * pivot.side:
            return float((closing[left] + opening[right]) / 2)
    return None
