"""Closed-bar signal replay with a shared portfolio and isolated position collateral."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import FUND_MS
from .strategy_snr import atr

E1 = "E1_FullTP"
E2 = "E2_PartialBE"
E3 = "E3_Fixed15R"
EXITS = (E1, E2, E3)


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    close: float
    mark_open: float
    mark_high: float
    mark_low: float
    mark_close: float
    funding: float
    tradeable: bool
    atr: float


class Tape:
    def __init__(self, market, config):
        first = next(iter(market.values()))["15m"]
        self.times = first.open_ms.to_numpy()
        self.closes = first.close_ms.to_numpy()
        self.fields = {}
        for symbol, data in market.items():
            bars = data["15m"]
            if not np.array_equal(bars.open_ms, self.times):
                raise ValueError("Symbol grids differ")
            funding = data["funding"].set_index("settlement_ms").funding_rate
            if np.any(funding.index.to_numpy() % FUND_MS != 0):
                raise ValueError("Funding must settle at 00:00, 08:00 or 16:00 UTC")
            rates = funding.reindex(self.times).fillna(0)
            fields = ["open", "high", "low", "close", "mark_open", "mark_high", "mark_low", "mark_close"]
            self.fields[symbol] = (*[bars[name].to_numpy() for name in fields], rates.to_numpy(),
                                   bars.available.to_numpy(), atr(bars, config.atr_length).to_numpy())

    def get(self, symbol, index):
        return Bar(*(column[index] for column in self.fields[symbol]))

    def window(self, start, end, symbol):
        view = object.__new__(Tape)
        view.times = self.times[start:end]
        view.closes = self.closes[start:end]
        view.fields = {symbol: tuple(column[start:end] for column in self.fields[symbol])}
        return view


def maker_through(side, limit, high, low, increment):
    return low <= limit * (1 - increment) if side == 1 else high >= limit * (1 + increment)


def post_only_crossed(side, limit, opening):
    return side * (opening - limit) <= 0


def funding_pnl(side, qty, mark, rate):
    return -side * qty * mark * rate


def stop_touched(side, stop, bar):
    return bar.low <= stop if side == 1 else bar.high >= stop


def stop_reference(side, stop, opening):
    return min(stop, opening) if side == 1 else max(stop, opening)


@dataclass
class Order:
    setup: object
    quantity: float | None = None


@dataclass
class Position:
    setup: object
    filled_idx: int
    initial_qty: float
    qty: float
    stop: float
    mark: float
    maker_fees: float = 0.0
    taker_fees: float = 0.0
    funding: float = 0.0
    remaining_funding: float = 0.0
    gross_price: float = 0.0
    slippage: float = 0.0
    insurance: float = 0.0
    mae_r: float = 0.0
    mfe_r: float = 0.0
    partial: bool = False
    trail_extreme: float | None = None
    realized_legs: list = field(default_factory=list)

    @property
    def margin(self):
        return self.qty * self.setup.entry

    def liquidation_price(self, maintenance):
        return ((self.setup.side - 1) * self.setup.entry - self.remaining_funding / self.qty) / (self.setup.side - maintenance)

    def breached(self, mark, maintenance):
        equity = self.margin + self.remaining_funding + self.qty * self.setup.side * (mark - self.setup.entry)
        return equity <= self.qty * mark * maintenance

    def observe(self, price):
        move = self.setup.side * (price - self.setup.entry) / self.setup.risk
        self.mae_r = min(self.mae_r, move)
        self.mfe_r = max(self.mfe_r, move)


@dataclass
class Replay:
    capital: float
    times: np.ndarray
    equity: np.ndarray
    gross_equity: np.ndarray
    gross_notional: np.ndarray
    outcomes: dict
    trades: list
    counts: Counter
    max_close_leverage: float


class Portfolio:
    def __init__(self, capital, variant, config, stop_slippage, taker_only):
        self.cash = self.capital = capital
        self.variant = variant
        self.config = config
        self.stop_slippage = stop_slippage
        self.taker_only = taker_only
        self.positions = {}
        self.outcomes = {}
        self.trades = []
        self.counts = Counter()
        self.friction = 0.0
        self.max_close_leverage = 0.0

    def equity(self):
        return self.cash + sum(p.qty * p.setup.side * (p.mark - p.setup.entry) for p in self.positions.values())

    def gross(self):
        return sum(p.qty * p.mark for p in self.positions.values())

    def mark(self, bars, field):
        for symbol, position in self.positions.items():
            mark = getattr(bars[symbol], field)
            if np.isfinite(mark):
                position.mark = mark

    def capacity(self, setup, reserved, size_for_risk):
        """Reserve 1x isolated margin and leverage headroom through protective stop levels."""
        cfg = self.config
        fee = cfg.taker_fee if self.taker_only else cfg.maker_fee
        equity = self.equity()
        if equity <= 0 or self.gross() > equity * cfg.gross_cap + 1e-9:
            return 0.0
        gross, stressed_equity, locked = 0.0, equity, 0.0
        for position in self.positions.values():
            side = position.setup.side
            stop = position.stop
            adverse = min(stop, position.mark) if side == 1 else max(stop, position.mark)
            adverse *= 1 - side * self.stop_slippage
            gross += position.qty * adverse
            stressed_equity += position.qty * (side * (adverse - position.mark) - cfg.taker_fee * adverse)
            locked += position.margin
        for order in reserved:
            other = order.setup
            adverse = other.stop * (1 - other.side * self.stop_slippage)
            gross += order.quantity * adverse
            stressed_equity += order.quantity * (other.side * (adverse - other.entry) - fee * other.entry
                                                 - cfg.taker_fee * adverse)
            locked += order.quantity * other.entry * (1 + fee)
        limit = setup.entry
        adverse = setup.stop * (1 - setup.side * self.stop_slippage)
        stress_unit = adverse + cfg.gross_cap * (setup.side * (limit - adverse) + limit * fee + adverse * cfg.taker_fee)
        return max(0.0, min(
            equity * cfg.risk_fraction / setup.risk if size_for_risk else float("inf"),
            (equity * cfg.gross_cap - self.gross() - sum(o.quantity * o.setup.entry * (1 + fee) for o in reserved))
            / (limit * (1 + cfg.gross_cap * fee)),
            (cfg.gross_cap * stressed_equity - gross) / stress_unit,
            (self.cash - locked) / (limit * (1 + fee)),
        ))

    def fund(self, symbol, bar):
        position = self.positions.get(symbol)
        if position is not None and bar.funding:
            flow = funding_pnl(position.setup.side, position.qty, position.mark, bar.funding)
            self.cash += flow
            position.funding += flow
            position.remaining_funding += flow
            self.friction -= flow

    def fill(self, order, index):
        setup, qty = order.setup, order.quantity
        position = Position(setup, index, qty, qty, setup.stop, setup.entry)
        self.positions[setup.symbol] = position
        fee = setup.entry * qty * (self.config.taker_fee if self.taker_only else self.config.maker_fee)
        if self.taker_only:
            position.taker_fees = fee
        else:
            position.maker_fees = fee
        self.cash -= fee
        self.friction += fee
        self.counts["filled"] += 1
        if self.gross() > self.equity() * self.config.gross_cap + 1e-7:
            raise AssertionError("1x portfolio admission cap exceeded")

    def close(self, position, qty, reference, reason, idx, times, phase, maker=False):
        setup = position.setup
        if not maker:
            price = reference * (1 - setup.side * self.stop_slippage)
        else:
            price = reference
        fee_maker = maker and not self.taker_only
        fee = price * qty * (self.config.maker_fee if fee_maker else self.config.taker_fee)
        gross = (reference - setup.entry) * setup.side * qty
        slippage = (reference - price) * setup.side * qty
        funding_allocated = position.remaining_funding * qty / position.qty
        credit = 0.0
        if reason == "liquidation":
            credit = max(0.0, -(qty * setup.entry + funding_allocated + gross - slippage - fee))
        position.remaining_funding -= funding_allocated
        position.qty -= qty
        position.gross_price += gross
        position.slippage += slippage
        position.insurance += credit
        position.maker_fees += fee if fee_maker else 0
        position.taker_fees += 0 if fee_maker else fee
        position.realized_legs.append(reason)
        self.cash += gross - slippage - fee + credit
        self.friction += fee + slippage - credit
        if position.qty > 0:
            return
        risk = setup.risk * position.initial_qty
        fees = position.maker_fees + position.taker_fees
        net = position.gross_price + position.funding - fees - position.slippage + position.insurance
        result = {
            "setup_id": setup.setup_id, "trade_id": setup.setup_id, "symbol": setup.symbol,
            "side": "long" if setup.side == 1 else "short", "signal_ms": setup.signal_ms,
            "filled": True, "fill_ms": int(times[position.filled_idx]), "exit_ms": int(times[idx]),
            "exit_reason": reason, "exit_phase": phase, "net_pnl_usdt": net, "net_r_multiple": net / risk,
            "gross_pnl_usdt": position.gross_price, "gross_r_multiple": position.gross_price / risk,
            "funding_pnl": position.funding, "maker_fees": position.maker_fees, "taker_fees": position.taker_fees,
            "slippage_cost": position.slippage, "fee_slippage_cost": fees + position.slippage,
            "insurance_credit": position.insurance, "mae_r": position.mae_r, "mfe_r": position.mfe_r,
            "holding_bars": idx - position.filled_idx + 1, "is_win_net": net > 0,
            "entry_notional": position.initial_qty * setup.entry, "entry_price": setup.entry, "risk_usdt": risk,
            "legs": len(position.realized_legs), "tp1_filled": position.partial,
        }
        self.trades.append(result)
        self.outcomes[setup.setup_id] = result
        del self.positions[setup.symbol]

    def open_risk(self, symbol, bar, idx, times):
        position = self.positions.get(symbol)
        if position is None or not bar.tradeable:
            return
        side = position.setup.side
        position.observe(bar.open)
        if position.breached(bar.mark_open, self.config.maintenance_margin):
            self.close(position, position.qty, bar.open, "liquidation", idx, times, "open")
        elif side * (bar.open - position.stop) <= 0:
            self.close(position, position.qty, bar.open, "stop", idx, times, "open")

    def intrabar(self, symbol, bar, idx, times, final):
        p = self.positions.get(symbol)
        if p is None or not bar.tradeable:
            return
        setup, cfg = p.setup, self.config
        side = setup.side
        new_entry = idx == p.filled_idx
        adverse = bar.low if side == 1 else bar.high
        favorable = bar.high if side == 1 else bar.low
        worst_mark = bar.mark_low if side == 1 else bar.mark_high
        if stop_touched(side, p.stop, bar):
            reference = p.stop if new_entry else stop_reference(side, p.stop, bar.open)
            p.observe(reference)
            self.close(p, p.qty, reference, "runner_stop" if p.partial else "stop", idx, times, "intrabar")
            return
        if p.breached(worst_mark, cfg.maintenance_margin):
            reference = p.liquidation_price(cfg.maintenance_margin)
            reference = min(bar.high, max(bar.low, reference))
            p.observe(reference)
            self.close(p, p.qty, reference, "liquidation", idx, times, "intrabar")
            return

        p.observe(adverse)
        if not new_entry:
            target = setup.extreme if self.variant == E1 or (self.variant == E2 and not p.partial) else (
                setup.entry + side * setup.risk * (2 if self.variant == E2 else 1.5))
            runner_target_valid = self.variant != E2 or not p.partial or side * (target - setup.extreme) > 0
            if runner_target_valid and maker_through(-side, target, bar.high, bar.low, cfg.limit_through):
                if self.variant == E2 and not p.partial:
                    p.observe(target)
                    p.partial = True
                    self.close(p, p.qty / 2, target, "tp1", idx, times, "intrabar", maker=True)
                    p.stop = setup.entry * (1 + side * cfg.be_buffer)
                    p.trail_extreme = target
                    if stop_touched(side, p.stop, bar):
                        self.close(p, p.qty, p.stop, "breakeven_stop", idx, times, "intrabar")
                        return
                    second = setup.entry + side * setup.risk * 2
                    if side * (second - target) > 0 and maker_through(-side, second, bar.high, bar.low, cfg.limit_through):
                        p.observe(second)
                        self.close(p, p.qty, second, "tp2", idx, times, "intrabar", maker=True)
                        return
                else:
                    reason = "tp2" if self.variant == E2 else "take_profit"
                    p.observe(target)
                    self.close(p, p.qty, target, reason, idx, times, "intrabar", maker=True)
                    return
            p.observe(favorable)
        p.observe(bar.close)
        max_hold = {E1: cfg.hold_e1, E2: cfg.hold_e2, E3: cfg.hold_e3}[self.variant]
        if final or idx - p.filled_idx + 1 >= max_hold:
            reason = "end_of_development" if final else "time_stop"
            self.close(p, p.qty, bar.close, reason, idx, times, "close")
        elif p.partial and np.isfinite(bar.atr):
            p.trail_extreme = side * max(side * p.trail_extreme, side * favorable)
            next_stop = p.trail_extreme - side * cfg.trail_atr * bar.atr
            p.stop = side * max(side * p.stop, side * next_stop)

    def enforce_cap(self, bars, idx, times, phase):
        if self.gross() > self.config.gross_cap * self.equity() + 1e-9:
            # Rebalance at the first executable risk snapshot after a leverage breach.
            symbols = sorted(self.positions, key=lambda s: (-self.positions[s].qty * self.positions[s].mark, s))
            for symbol in symbols:
                if self.gross() <= self.config.gross_cap * self.equity() + 1e-9:
                    break
                if bars[symbol].tradeable:
                    p = self.positions[symbol]
                    self.close(p, p.qty, getattr(bars[symbol], phase), "leverage_exit", idx, times, phase)


def _reject(portfolios, setup, reason):
    for portfolio in portfolios.values():
        portfolio.counts[reason] += 1
        portfolio.outcomes[setup.setup_id] = {"setup_id": setup.setup_id, "filled": False, "exit_reason": reason}


def simulate(tape, setups, config, variants=EXITS, capital=None, slippage=None, taker_only=False):
    """Share order eligibility, timestamps, prices and size across requested exit variants."""
    capital = config.capital if capital is None else capital
    slippage = config.stop_slippage if slippage is None else slippage
    portfolios = {variant: Portfolio(capital, variant, config, slippage, taker_only) for variant in variants}
    scheduled = defaultdict(list)
    for setup in setups:
        scheduled[setup.signal_idx + 1].append(setup)
    for ideas in scheduled.values():
        ideas.sort(key=lambda setup: (setup.symbol, setup.setup_id))
    segments = sorted(scheduled)
    for portfolio in portfolios.values():
        portfolio.counts["setups"] = len(setups)

    pendings = {}
    n = len(tape.times)
    arrays = {variant: np.full((3, n), np.nan) for variant in variants}
    last = 0
    i = 0
    upcoming = 0
    while i < n:
        if not pendings and not any(p.positions for p in portfolios.values()):
            jump = min(segments[upcoming] if upcoming < len(segments) else n, n)
            for variant, p in portfolios.items():
                arrays[variant][:, i:jump] = np.array([p.cash, p.cash + p.friction, 0])[:, None]
            i = jump
            if i == n:
                break
        if upcoming < len(segments) and i == segments[upcoming]:
            upcoming += 1
        bars = {symbol: tape.get(symbol, i) for symbol in tape.fields}
        for p in portfolios.values():
            p.mark(bars, "mark_open")
            for symbol, bar in bars.items():
                p.fund(symbol, bar)
                p.open_risk(symbol, bar, i, tape.times)
            p.enforce_cap(bars, i, tape.times, "open")

        for setup in scheduled.get(i, ()):
            if setup.symbol in pendings or any(setup.symbol in p.positions for p in portfolios.values()):
                _reject(portfolios, setup, "symbol_busy")
            else:
                pendings[setup.symbol] = Order(setup)

        reserved = []
        for symbol, order in sorted(pendings.items(), key=lambda item: (item[1].setup.signal_idx, item[0])):
            setup = order.setup
            bar = bars[symbol]
            if i > setup.signal_idx + config.order_wait:
                reason = "expired"
            elif not bar.tradeable:
                reason = "untradable_gap"
            elif post_only_crossed(setup.side, setup.entry, bar.open):
                reason = "post_only_cross"
            else:
                new = order.quantity is None
                capacity = min(p.capacity(setup, reserved, new) for p in portfolios.values())
                if new:
                    order.quantity = capacity
                if order.quantity * setup.entry < config.min_notional:
                    reason = "min_notional"
                elif order.quantity > capacity + 1e-12:
                    reason = "capacity_changed"
                else:
                    reserved.append(order)
                    continue
            _reject(portfolios, setup, reason)
            del pendings[symbol]

        # Size and reserve all orders using the opening snapshot before inspecting intrabar trade ranges.
        for order in reserved:
            setup = order.setup
            bar = bars[setup.symbol]
            if maker_through(setup.side, setup.entry, bar.high, bar.low, config.limit_through):
                for p in portfolios.values():
                    p.fill(order, i)
                del pendings[setup.symbol]

        for variant, p in portfolios.items():
            exposed_at_open_or_fill = p.gross()
            for symbol, bar in bars.items():
                p.intrabar(symbol, bar, i, tape.times, final=i == n - 1)
            p.mark(bars, "mark_close")
            p.enforce_cap(bars, i, tape.times, "close")
            equity = p.equity()
            gross = p.gross()
            if equity > 0:
                p.max_close_leverage = max(p.max_close_leverage, gross / equity)
            arrays[variant][:, i] = equity, equity + p.friction, exposed_at_open_or_fill
        last = i
        i += 1

    for order in pendings.values():
        _reject(portfolios, order.setup, "end_of_development")
    for index in segments[upcoming:]:
        for setup in scheduled[index]:
            _reject(portfolios, setup, "end_of_development")

    result = {}
    for variant, p in portfolios.items():
        if p.positions:
            raise ValueError(f"Development ended while a position lacked an executable terminal bar at index {last}")
        curve, gross_curve, exposure = arrays[variant]
        if len(p.outcomes) != len(setups) or not np.isfinite(curve).all():
            raise ValueError("Replay failed to account for every setup or marked equity observation")
        if not np.isclose(curve[-1], capital + sum(row["net_pnl_usdt"] for row in p.trades), atol=1e-7):
            raise AssertionError("Closed-trade net PnL did not reconcile with equity")
        result[variant] = Replay(capital, tape.times, curve, gross_curve, exposure, p.outcomes, p.trades,
                                 p.counts, p.max_close_leverage)
    return result
