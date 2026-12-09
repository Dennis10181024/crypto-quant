"""Read-only Binance public feed. All timestamps use milliseconds since the UTC epoch."""
from dataclasses import dataclass
import json
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd

from ..config import BAR_MS, FUND_MS, SYMBOLS
from ..engine import Bar

FOUR_HOURS = 16 * BAR_MS
BUFFER_MS = 20_000
STALE_MS = 180_000
FIELDS = ("open_ms", "open", "high", "low", "close", "volume", "close_ms")


def now_ms():
    return time.time_ns() // 1_000_000


def iso(ms):
    return pd.Timestamp(ms, unit="ms", tz="UTC").isoformat()


def boundary_for(now, step=BAR_MS):
    return (now - BUFFER_MS) // step * step


class FeedError(RuntimeError):
    """The public feed could not provide the requested observation."""


@dataclass(frozen=True)
class Rules:
    step: str | None = None
    tick: str | None = None
    minimum: float = 10.0


class BinancePublic:
    def request(self, endpoint, **query):
        url = "https://fapi.binance.com/fapi/v1/" + endpoint
        if query:
            url += "?" + urlencode(query)
        try:
            with urlopen(Request(url, headers={"Accept": "application/json"}), timeout=12) as response:
                return json.load(response)
        except (OSError, ValueError) as failure:
            raise FeedError(f"Binance public request failed at {endpoint}: {type(failure).__name__}") from failure

    def server_time(self):
        try:
            stamp = int(self.request("time")["serverTime"])
        except (KeyError, TypeError, ValueError, OverflowError) as failure:
            raise FeedError("Invalid Binance server time") from failure
        if stamp <= 0:
            raise FeedError("Invalid Binance server time")
        return stamp

    def candles(self, symbol, interval, start, end, *, mark=False):
        step = {"15m": BAR_MS, "4h": FOUR_HOURS}[interval]
        endpoint = "markPriceKlines" if mark else "klines"
        sequence = []
        for at in range(start, end, step * 1000):
            stop = min(end, at + step * 1000)
            result = self.request(endpoint, symbol=symbol, interval=interval, startTime=at, endTime=stop - 1, limit=1000)
            if not isinstance(result, list):
                raise FeedError(f"Unexpected {endpoint} format")
            sequence.extend((int(row[0]), *(float(x) for x in row[1:6]), int(row[6]))
                            for row in result if at <= int(row[0]) and int(row[6]) < stop)
        frame = pd.DataFrame(sequence, columns=FIELDS)
        if len(frame) and (frame.open_ms.duplicated().any() or not frame.open_ms.is_monotonic_increasing
                           or not frame.close_ms.eq(frame.open_ms + step - 1).all()
                           or not np.isfinite(frame[["open", "high", "low", "close"]]).all().all()):
            raise FeedError(f"Invalid {endpoint} chronology or prices")
        return frame

    def funding(self, symbol, start, end):
        records = []
        for first in range(start, end, 999 * FUND_MS):
            last = min(end, first + 999 * FUND_MS)
            response = self.request("fundingRate", symbol=symbol, startTime=first, endTime=last - 1, limit=1000)
            if not isinstance(response, list):
                raise FeedError("Unexpected Binance funding format")
            for row in response:
                at = int(row["fundingTime"])
                slot = at // FUND_MS * FUND_MS
                if first <= at < last and at - slot <= 60_000:
                    records.append((slot, at, float(row["fundingRate"])))
        out = pd.DataFrame(records, columns=["settlement_ms", "source_ms", "funding_rate"])
        if len(out) and (out.settlement_ms.duplicated().any()
                         or not out.source_ms.is_monotonic_increasing
                         or not np.isfinite(out.funding_rate).all()):
            raise FeedError("Invalid historical funding records")
        return out

    def closed(self, start, end):
        result = {}
        for symbol in SYMBOLS:
            trades = self.candles(symbol, "15m", start, end)
            marks = self.candles(symbol, "15m", start, end, mark=True)
            if trades.empty or marks.empty:
                raise FeedError(f"No closed 15m trade/mark candle for {symbol}")
            indices = pd.Index(np.arange(start, end, BAR_MS), name="open_ms")
            merged = trades.set_index("open_ms").reindex(indices)
            for key in ("open", "high", "low", "close"):
                merged[f"mark_{key}"] = marks.set_index("open_ms")[key].reindex(indices)
            merged["available"] = merged.open.notna() & merged.mark_open.notna()
            merged["close_ms"] = indices + BAR_MS - 1
            result[symbol] = merged.reset_index()
        return result

    def warm(self, start, end, asof):
        return {symbol: {"four": self.candles(symbol, "4h", start, end),
                         "funding": self.funding(symbol, start - 3 * 86_400_000, asof + 1)}
                for symbol in SYMBOLS}

    def opening(self, boundary):
        result = {}
        for symbol in SYMBOLS:
            trade = self.candles(symbol, "15m", boundary, boundary + BAR_MS)
            mark = self.candles(symbol, "15m", boundary, boundary + BAR_MS, mark=True)
            if trade.empty or mark.empty:
                raise FeedError(f"The current opening print is unavailable for {symbol}")
            px, mp = float(trade.open.iloc[0]), float(mark.open.iloc[0])
            result[symbol] = Bar(px, px, px, px, mp, mp, mp, mp, 0.0, True, np.nan)
        return result

    def quotes(self):
        payload = self.request("ticker/bookTicker")
        rows = {row["symbol"]: row for row in payload if row["symbol"] in SYMBOLS}
        out = {symbol: (float(rows[symbol]["bidPrice"]), float(rows[symbol]["askPrice"])) for symbol in SYMBOLS}
        if any(not np.isfinite([bid, ask]).all() or not 0 < bid <= ask for bid, ask in out.values()):
            raise FeedError("Invalid top-of-book prices")
        if any(int(rows[symbol].get("time", 0)) > 0 and now_ms() - int(rows[symbol]["time"]) > STALE_MS
               for symbol in SYMBOLS):
            raise FeedError("Binance top-of-book data is stale")
        return out

    def rules(self):
        records = {x["symbol"]: x for x in self.request("exchangeInfo")["symbols"] if x["symbol"] in SYMBOLS}
        result = {}
        for symbol in SYMBOLS:
            filters = {f["filterType"]: f for f in records[symbol]["filters"]}
            steps = [filters[key]["stepSize"] for key in ("MARKET_LOT_SIZE", "LOT_SIZE") if key in filters]
            limit = filters["MIN_NOTIONAL"]
            step = max((x for x in steps if float(x) > 0), key=float)
            tick = filters["PRICE_FILTER"]["tickSize"]
            minimum = float(limit["notional"] if "notional" in limit else limit["minNotional"])
            if not np.isfinite([float(step), float(tick), minimum]).all() or float(tick) <= 0 or minimum <= 0:
                raise FeedError(f"Invalid exchangeInfo filters for {symbol}")
            result[symbol] = Rules(step, tick, max(10., minimum))
        return result
