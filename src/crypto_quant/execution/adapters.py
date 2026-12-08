"""Local, mock and guarded CCXT adapters for BTC/ETH linear futures."""
from dataclasses import dataclass, replace
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from math import lcm
import os
import re
from urllib.parse import urlsplit

import numpy as np
import pandas as pd

from ..config import BAR_MS, SYMBOLS
from ..engine import Bar
from ..trend_engine import SLIPPAGE, TAKER
from .market import FOUR_HOURS, BinancePublic, FeedError, Rules, now_ms


@dataclass(frozen=True)
class Fill:
    order_id: str
    quantity: float
    price: float
    fee: float
    venue_ms: int | None = None
    trigger_ms: int | None = None


@dataclass(frozen=True)
class Stop:
    client_id: str
    symbol: str
    quantity: float
    trigger: float


def round_step(quantity, step, up=False):
    if step is None:
        return quantity
    value = Decimal(str(quantity))
    size = Decimal(step)
    units = value / size
    nearest = units.to_integral_value()
    # Position arithmetic may land a few floating-point places away from a legal step.
    if abs(units - nearest) <= Decimal("1e-10"):
        return float(nearest * size)
    return float(units.to_integral_value(rounding=ROUND_CEILING if up else ROUND_FLOOR) * size)


def common_increment(native, overlay):
    if native is None or overlay is None:
        return native or overlay
    a, b = Decimal(native), Decimal(overlay)
    unit = Decimal(1).scaleb(min(a.as_tuple().exponent, b.as_tuple().exponent))
    return str(unit * lcm(int(a / unit), int(b / unit)))


@dataclass(frozen=True)
class OrderQuantity:
    legal: float
    submit: float
    mainnet_rejection_reason: str | None
    constraint: str | None

    @property
    def mainnet_would_reject(self):
        return self.mainnet_rejection_reason is not None


def order_quantity(quantity, reference, native, mainnet, protective):
    step = common_increment(native.step, mainnet.step) if mainnet else native.step
    legal = round_step(quantity, step)
    cause = None
    if legal <= 0:
        cause = "venue_step"
    elif not protective and legal * reference < max(native.minimum, mainnet.minimum if mainnet else 0.):
        legal, cause = 0., "venue_notional"
    # A compatible Demo close clears actual residual risk even if a legacy position
    # is off the mainnet grid. The two quantities remain visible in the journal.
    submit = round_step(quantity, native.step) if protective else legal
    rejection = None
    if mainnet:
        mainnet_qty = round_step(quantity, mainnet.step)
        if mainnet_qty <= 0 or (protective and submit != round_step(submit, mainnet.step)):
            rejection = "mainnet_step_size"
        elif cause == "venue_notional" and round_step(quantity, step) * reference < mainnet.minimum:
            rejection = "mainnet_min_notional"
    return OrderQuantity(legal, submit, rejection, cause)


class BaseFuturesAdapter:
    name = "adapter"
    remote = False

    def __init__(self, feed):
        self.feed = feed
        self.stops = {}
        self.symbol_rules = None
        self.mainnet_rules = {}
        self.mainnet_spec_overlay = False
        self.mainnet_specs_at = None

    def start(self):
        self.symbol_rules = self.feed.rules()

    def refresh_mainnet_specs(self, at):
        if self.mainnet_spec_overlay and (self.mainnet_specs_at is None or at - self.mainnet_specs_at >= FOUR_HOURS):
            self.mainnet_rules = self.feed.rules()
            self.mainnet_specs_at = at
        return self.mainnet_rules

    def place_stop(self, request):
        self.stops[request.client_id] = request

    def cancel_stop(self, request):
        self.stops.pop(request.client_id, None)

    def open_stops(self):
        return self.stops.copy()

    def market(self, client_id, symbol, direction, qty, reference, reduce_only, *, modeled):
        raise NotImplementedError


class LocalLivePaperAdapter(BaseFuturesAdapter):
    name = "local-paper"

    def __init__(self, feed=None, *, mainnet_spec_overlay=True):
        super().__init__(feed or BinancePublic())
        self.mainnet_spec_overlay = mainnet_spec_overlay
        self.quotes = {}

    def start(self):
        # Paper has no remote venue filters of its own. The public overlay is the
        # executable filter, above the frozen model's 10 USDT minimum.
        self.symbol_rules = dict.fromkeys(SYMBOLS, Rules())

    def prepare_quotes(self):
        self.quotes = self.feed.quotes()

    def market(self, client_id, symbol, direction, qty, reference, reduce_only, *, modeled):
        if modeled:
            px = reference * (1 + direction * SLIPPAGE)
        else:
            px = self.quotes[symbol][int(direction > 0)]
        return Fill(client_id, qty, px, qty * px * TAKER)


class HistoricalFeed:
    """The same feed interface on an immutable, prevalidated candle/funding fixture."""
    def __init__(self, market):
        self.market = market
        self.data = {symbol: data["15m"].set_index("open_ms", drop=False) for symbol, data in market.items()}

    def warm(self, start, end, asof):
        return {s: {"four": values["4h"].loc[values["4h"].open_ms.ge(start) & values["4h"].close_ms.lt(end)],
                    "funding": values["funding"].loc[values["funding"].source_ms.between(start - 259_200_000, asof)]}
                for s, values in self.market.items()}

    def funding(self, symbol, start, end):
        frame = self.market[symbol]["funding"]
        return frame.loc[frame.source_ms.ge(start) & frame.source_ms.lt(end)]

    def closed(self, start, end):
        return {symbol: frame.loc[start:end - 1].reset_index(drop=True) for symbol, frame in self.data.items()}

    def opening(self, ts):
        output = {}
        for symbol, data in self.data.items():
            bar = data.loc[ts]
            output[symbol] = Bar(bar.open, bar.open, bar.open, bar.open, bar.mark_open, bar.mark_open,
                                 bar.mark_open, bar.mark_open, 0., bool(bar.available), np.nan)
        return output

    def rules(self):
        return {s: Rules() for s in self.market}


class MockExchangeAdapter(LocalLivePaperAdapter):
    name = "mock"

    def __init__(self, market):
        super().__init__(HistoricalFeed(market), mainnet_spec_overlay=False)

    def prepare_quotes(self):
        pass

    def market(self, client_id, symbol, direction, qty, reference, reduce_only, *, modeled):
        return super().market(client_id, symbol, direction, qty, reference, reduce_only, modeled=True)


class CCXTDemo(BaseFuturesAdapter):
    remote = True

    def __init__(self, exchange_name, venue, *, live_mainnet=False):
        # This release is Demo-only, even when a user explicitly enables the mainnet interlock.
        if live_mainnet and os.environ.get("I_UNDERSTAND_REAL_MONEY") != "YES":
            raise ValueError("Mainnet requires the explicit real-money environment interlock")
        if live_mainnet:
            raise ValueError("Phase 3 provides only private demo order routes")
        key = os.environ.get(f"{venue}_DEMO_API_KEY")
        secret = os.environ.get(f"{venue}_DEMO_API_SECRET")
        if not key or not secret:
            raise ValueError(f"Set the dedicated {venue} Demo API credentials or use local-paper")
        import ccxt

        super().__init__(BinancePublic())
        self.exchange = getattr(ccxt, exchange_name)({"apiKey": key, "secret": secret, "timeout": 12_000,
            "enableRateLimit": True, "options": {"defaultType": "swap", "defaultSubType": "linear",
                                                "fetchCurrencies": False, "fetchMarkets": {"types": ["linear"]}}})
        self.exchange.enable_demo_trading(True)
        fetch = self.exchange.fetch
        hosts = {"demo-fapi.binance.com", "demo.binance.com"} if venue == "BINANCE" else {"api-demo.bybit.com"}

        def demo_fetch(url, *args, **kwargs):
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.hostname not in hosts:
                raise RuntimeError(f"Private client rejected non-demo route: {parsed.hostname}")
            return fetch(url, *args, **kwargs)

        self.exchange.fetch = demo_fetch
        self.exchange.session.max_redirects = 0
        self.bybit = venue == "BYBIT"
        self.names = {s: s[:-4] + "/USDT:USDT" for s in SYMBOLS}
        self.name = venue.lower() + "-demo"

    def bybit_isolated(self):
        return self.exchange.privateGetV5AccountInfo()["result"].get("marginMode") == "ISOLATED_MARGIN"

    def binance_isolated_1x(self, symbol):
        rows = self.exchange.fapiPrivateGetSymbolConfig({"symbol": symbol})
        return isinstance(rows, list) and any(
            row.get("symbol") == symbol and str(row.get("marginType")).upper() == "ISOLATED"
            and float(row.get("leverage") or 0) == 1 for row in rows
        )

    def position_isolated_1x(self, symbol, position, bybit_isolated):
        if self.bybit:
            return bybit_isolated and float(position.get("leverage") or 0) == 1
        # Binance positionRisk V3 omits leverage and marginType. Verify both using signed symbol settings.
        return self.binance_isolated_1x(symbol)

    def start(self):
        exchange = self.exchange
        exchange.load_markets()
        existing = [p for p in exchange.fetch_positions() if float(p.get("contracts") or 0)]
        if any(p["symbol"] not in self.names.values() or p.get("side") != "long" or p.get("hedged")
               for p in existing):
            raise RuntimeError("Use a dedicated one-way USD-M Demo account with only managed BTC/ETH longs")
        isolated = self.bybit and self.bybit_isolated()
        if self.bybit and not isolated and not existing:
            exchange.set_margin_mode("isolated")
            isolated = self.bybit_isolated()
        if self.bybit and not isolated:
            raise RuntimeError("Bybit Demo requires an isolated UTA balance")
        symbol_rules = {}
        for symbol, name in self.names.items():
            found = next((p for p in existing if p["symbol"] == name), None)
            if found and not self.position_isolated_1x(symbol, found, isolated):
                raise RuntimeError(f"An existing {symbol} position lacks isolated 1x margin")
            if not found:
                if self.bybit or (not existing and name == next(iter(self.names.values()))):
                    try:
                        exchange.set_position_mode(False, name)
                    except Exception as exc:
                        if not any(code in str(exc) for code in ("-4059", "110025")):
                            raise
                if not self.bybit:
                    try:
                        exchange.set_margin_mode("isolated", name)
                    except Exception as exc:
                        message = str(exc)
                        if (type(exc).__name__ != "MarginModeAlreadySet" and not re.search(r"(?<!\d)-4046(?!\d)", message)
                                and "no need to change margin type" not in message.lower()):
                            raise
                try:
                    exchange.set_leverage(1, name)
                except Exception as exc:
                    if "110043" not in str(exc):  # Bybit leverage already set.
                        raise
            market = exchange.market(name)
            if float(market.get("contractSize") or 1) != 1:
                raise RuntimeError("The execution ledger requires one base unit per quantity unit")
            limits = market["limits"]
            filters = {f["filterType"]: f for f in market["info"].get("filters", [])}
            steps = [str(market["precision"]["amount"])] + [
                filters[k]["stepSize"] for k in ("MARKET_LOT_SIZE", "LOT_SIZE") if k in filters
            ]
            symbol_rules[symbol] = Rules(max(steps, key=float), str(market["precision"]["price"]),
                                         max(10.0, float(limits["cost"]["min"] or 10.0)))
        self.symbol_rules = symbol_rules

    def prepare_quotes(self):
        self.quotes, self.risk_marks = {}, {}
        for symbol, name in self.names.items():
            orderbook = self.exchange.fetch_order_book(name, 5)
            self.quotes[symbol] = (float(orderbook["bids"][0][0]), float(orderbook["asks"][0][0]))
            mark = self.exchange.fetch_funding_rate(name).get("markPrice")
            if mark is None or not np.isfinite(mark) or mark <= 0:
                raise FeedError(f"Missing {self.name} mark price for {symbol}")
            self.risk_marks[symbol] = float(mark)

    def account(self):
        equity = self.exchange.fetch_balance({"type": "swap" if self.bybit else "future"}).get("USDT", {})
        total = float(equity["total"])
        isolated = self.bybit and self.bybit_isolated()
        if self.bybit and not isolated:
            raise RuntimeError("Bybit Demo account is no longer isolated")
        positions = {}
        unrealized = 0.0
        for item in self.exchange.fetch_positions():
            qty = float(item.get("contracts") or 0)
            if not qty:
                continue
            name = item["symbol"]
            symbol = name.split("/")[0] + "USDT"
            if (self.names.get(symbol) != name or item.get("side") != "long" or item.get("hedged")
                    or not self.position_isolated_1x(symbol, item, isolated)):
                raise RuntimeError("Demo account position failed the isolated 1x one-way policy")
            positions[symbol] = (qty, float(item["entryPrice"]), float(item["markPrice"]))
            unrealized += float(item.get("unrealizedPnl") or 0)
        return (total, total + unrealized, positions) if self.bybit else (total - unrealized, total, positions)

    def fill(self, order, client_id):
        qty = float(order.get("filled") or 0)
        if not qty or not order.get("average"):
            raise RuntimeError("Demo order has no authoritative executed quantity or average price")
        fee = order.get("fee")
        traded_at = order.get("lastTradeTimestamp")
        if not fee or fee.get("cost") is None or traded_at is None:
            trades = self.exchange.fetch_my_trades(order["symbol"], order.get("timestamp"), 100)
            legs = [t for t in trades if str(t["order"]) == str(order["id"])]
            if not legs or abs(sum(float(t["amount"]) for t in legs) - qty) > 1e-8:
                raise RuntimeError("Demo execution fees are still unreconciled")
            fees = [t.get("fee") or {} for t in legs]
            if any(t.get("currency") != "USDT" or t.get("cost") is None for t in fees):
                raise RuntimeError("Demo execution fee currency is not USDT")
            fee = {"cost": sum(float(t["cost"]) for t in fees), "currency": "USDT"}
            if all(t.get("timestamp") is not None for t in legs):
                traded_at = max(t["timestamp"] for t in legs)
        if fee.get("currency") != "USDT":
            raise RuntimeError("Demo execution fee currency is not USDT")
        return Fill(str(order.get("id") or client_id), qty, float(order["average"]),
                    float(fee["cost"]), traded_at)

    def market(self, client_id, symbol, direction, qty, reference, reduce_only, *, modeled):
        name = self.names[symbol]
        if not reduce_only:
            if self.bybit:
                rows = self.exchange.privateGetV5PositionList({"category": "linear", "symbol": symbol})["result"]["list"]
                valid = self.bybit_isolated() and any(int(row["positionIdx"]) == 0
                    and float(row.get("leverage") or 0) == 1 for row in rows)
            else:
                valid = self.binance_isolated_1x(symbol)
            if not valid:
                raise RuntimeError("Venue refused to verify isolated 1x settings before entry")
        side = "buy" if direction > 0 else "sell"
        params = ({"orderLinkId": client_id, "positionIdx": 0} if self.bybit else
                  {"newClientOrderId": client_id, "newOrderRespType": "RESULT"})
        order = self.exchange.create_order(name, "market", side, qty, params={**params, "reduceOnly": reduce_only})
        if order.get("status") != "closed" or not order.get("average"):
            lookup = {"acknowledged": True} if self.bybit else {}
            order = self.exchange.fetch_order(order["id"], name, lookup)
        return self.fill(order, client_id)

    def open_stops(self):
        valid = {}
        for symbol, name in self.names.items():
            if self.bybit:
                orders = self.exchange.fetch_open_orders(name, params={"orderFilter": "StopOrder"})
                for item in orders:
                    raw = item["info"]
                    if (item["side"] == "sell" and raw.get("reduceOnly") and int(raw.get("triggerDirection", 0)) == 2
                            and raw.get("triggerBy") == "LastPrice"):
                        cid = raw["orderLinkId"]
                        valid[cid] = Stop(cid, symbol, float(raw["qty"]), float(raw["triggerPrice"]))
            else:
                rows = self.exchange.fapiPrivateGetOpenAlgoOrders({"symbol": symbol})
                for raw in rows:
                    if (raw.get("side") == "SELL" and str(raw.get("reduceOnly")).lower() == "true"
                            and raw.get("orderType") == "STOP_MARKET" and raw.get("workingType") == "CONTRACT_PRICE"):
                        cid = raw["clientAlgoId"]
                        valid[cid] = Stop(cid, symbol, float(raw["quantity"]), float(raw["triggerPrice"]))
        return valid

    def place_stop(self, request):
        if self.bybit:
            self.exchange.create_order(self.names[request.symbol], "market", "sell", request.quantity, params={
                "triggerPrice": request.trigger, "triggerDirection": 2, "triggerBy": "LastPrice",
                "orderLinkId": request.client_id, "positionIdx": 0, "reduceOnly": True, "closeOnTrigger": True})
        else:
            market = self.names[request.symbol]
            self.exchange.fapiPrivatePostAlgoOrder({"algoType": "CONDITIONAL", "symbol": request.symbol,
                "side": "SELL", "type": "STOP_MARKET", "workingType": "CONTRACT_PRICE",
                "quantity": self.exchange.amount_to_precision(market, request.quantity),
                "triggerPrice": self.exchange.price_to_precision(market, request.trigger),
                "reduceOnly": "true", "clientAlgoId": request.client_id})

    def cancel_stop(self, request):
        if self.bybit:
            self.exchange.privatePostV5OrderCancel({"category": "linear", "symbol": request.symbol,
                                                      "orderLinkId": request.client_id, "orderFilter": "StopOrder"})
        else:
            self.exchange.fapiPrivateDeleteAlgoOrder({"clientAlgoId": request.client_id})

    def stop_fill(self, request):
        name = self.names[request.symbol]
        if self.bybit:
            raw = self.exchange.privateGetV5OrderHistory(
                {"category": "linear", "symbol": request.symbol, "orderLinkId": request.client_id})
            records = raw.get("result", {}).get("list", [])
            if records and float(records[0].get("cumExecQty") or 0) > 0:
                return self.fill(self.exchange.parse_order(records[0], self.exchange.market(name)), request.client_id)
        else:
            raw = self.exchange.fapiPrivateGetAlgoOrder({"clientAlgoId": request.client_id})
            actual = raw.get("actualOrderId")
            if actual and str(actual) != "0":
                order = self.exchange.fetch_order(str(actual), name)
                if float(order.get("filled") or 0) > 0:
                    fill = self.fill(order, request.client_id)
                    return replace(fill, trigger_ms=int(raw.get("triggerTime") or 0) or None)
        return None

    def funding_cashflow(self, symbol, ts):
        items = self.exchange.fetch_funding_history(self.names[symbol], ts - 1000, 25)
        matches = [item for item in items if item.get("timestamp") and abs(item["timestamp"] - ts) <= 60_000]
        if len(matches) != 1 or matches[0].get("amount") is None:
            return None
        return float(matches[0]["amount"])


class BinanceFuturesDemoAdapter(CCXTDemo):
    def __init__(self, *, live_mainnet=False, mainnet_spec_overlay=True):
        super().__init__("binanceusdm", "BINANCE", live_mainnet=live_mainnet)
        self.mainnet_spec_overlay = mainnet_spec_overlay

    def market(self, client_id, symbol, direction, qty, reference, reduce_only, *, modeled):
        if self.mainnet_spec_overlay and not reduce_only:
            rules = (self.mainnet_rules or self.refresh_mainnet_specs(now_ms()))[symbol]
            quote = getattr(self, "quotes", {}).get(symbol, (reference, reference))[int(direction > 0)]
            checked = order_quantity(qty, min(quote, reference), self.symbol_rules[symbol], rules, False)
            if not checked.submit or checked.submit != qty:
                raise RuntimeError("Binance Demo market quantity does not meet the mainnet exchangeInfo overlay")
        return super().market(client_id, symbol, direction, qty, reference, reduce_only, modeled=modeled)


class BybitV5DemoAdapter(CCXTDemo):
    def __init__(self, *, live_mainnet=False):
        super().__init__("bybit", "BYBIT", live_mainnet=live_mainnet)
