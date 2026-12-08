"""Exposure-matched null, passive spot proxy, and Phase 1.5 evaluation metrics."""
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from .analytics import DAY_MS, equity_metrics, percentiles, trade_metrics
from .engine import Replay
from .strategies.trend_strategies import Target
from .trend_engine import simulate_targets


def recovery(times, equity, capital):
    curve = np.r_[capital, equity]
    stamp = np.r_[times[0], times]
    running = np.maximum.accumulate(curve)
    trough = int(np.argmax(1 - curve / running))
    peak = np.flatnonzero(curve[:trough + 1] >= running[trough])[-1]
    crossing = np.flatnonzero(curve[trough:] >= curve[peak])
    if not len(crossing):
        return {"recovery_days": None, "underwater_days": (stamp[-1] - stamp[peak]) / DAY_MS}
    recovered = trough + crossing[0]
    return {"recovery_days": (stamp[recovered] - stamp[trough]) / DAY_MS,
            "underwater_days": (stamp[recovered] - stamp[peak]) / DAY_MS}


def summary(replay):
    gross = replay.gross_notional
    if hasattr(replay, "long_weight"):
        long, short = replay.long_weight, replay.short_weight
        executed = replay.turnover
        minimum = replay.min_order_notional
    else:
        long = np.minimum(gross / replay.equity, 1.0)
        short = np.zeros(len(long))
        executed = sum(row["taker_fees"] / row.get("fee_rate", 0.00055) for row in replay.trades)
        minimum = None
    years = (replay.times[-1] // DAY_MS - replay.times[0] // DAY_MS + 1) / 365
    net = np.array([trade["net_pnl_usdt"] for trade in replay.trades], dtype=float)
    wins, losses = net[net > 0], net[net < 0]
    payoff = float(wins.mean() / -losses.mean()) if len(wins) and len(losses) else None
    return {
        **equity_metrics(replay.times, replay.equity, replay.gross_equity, replay.capital, replay.capital),
        **trade_metrics(replay.trades),
        **recovery(replay.times, replay.equity, replay.capital),
        "payoff_ratio": payoff,
        "long_exposure": float(np.mean(long)), "short_exposure": float(np.mean(short)),
        "annualized_turnover": float(executed / np.mean(replay.equity) / years),
        "max_gross": replay.max_close_leverage, "min_order_usdt": minimum,
        "liquidations": replay.counts["liquidation"], "min_order_skips": replay.counts["min_notional_skips"],
        "cap_interventions": replay.counts["leverage_exit"],
        "mean_holding_hours": np.mean([row["holding_bars"] for row in replay.trades]) / 4 if replay.trades else None,
    }


def yearly_breakdown(replay):
    years = pd.to_datetime(replay.times, unit="ms", utc=True).year.to_numpy()
    result = {}
    for year in range(2020, 2025):
        year_range = np.flatnonzero(years == year)
        start = year_range[0]
        capital = replay.equity[start - 1] if start else replay.capital
        gross = replay.gross_equity[start - 1] if start else replay.capital
        trades = [row for row in replay.trades if pd.Timestamp(row["exit_ms"], unit="ms", tz="UTC").year == year]
        short = [row for row in trades if row["side"] == "short"]
        long = [row for row in trades if row["side"] == "long"]
        result[year] = {
            **equity_metrics(replay.times[year_range], replay.equity[year_range], replay.gross_equity[year_range],
                             capital, gross),
            **trade_metrics(trades),
            "long_closed_pnl": sum(row["net_pnl_usdt"] for row in long),
            "short_closed_pnl": sum(row["net_pnl_usdt"] for row in short),
            "short_funding": sum(row["funding_pnl"] for row in short), "short_closed": len(short),
        }
    return result


def spot_proxy(tape, symbols, capital):
    """Passive 10 bps buy-and-hold using the traded contract prices as an explicit spot proxy."""
    entry_rate = 0.0010
    start = np.array([tape.fields[symbol][0][0] for symbol in symbols])
    close = np.stack([tape.fields[symbol][3] for symbol in symbols])
    quantity = capital / (len(symbols) * (1 + entry_rate)) / start
    fee = quantity * start * entry_rate
    equity = quantity @ close
    trades = []
    for j, symbol in enumerate(symbols):
        gross = quantity[j] * (close[j, -1] - start[j])
        trades.append({
            "trade_id": f"spot-proxy-{symbol}", "symbol": symbol, "side": "long",
            "fill_ms": int(tape.times[0]), "exit_ms": int(tape.times[-1]), "exit_phase": "close",
            "net_pnl_usdt": gross - fee[j], "gross_pnl_usdt": gross, "net_r_multiple": None,
            "funding_pnl": 0.0, "taker_fees": fee[j], "fee_rate": entry_rate, "maker_fees": 0.0,
            "slippage_cost": 0.0, "insurance_credit": 0.0, "holding_bars": len(tape.times),
        })
    return Replay(capital, tape.times, equity, equity + fee.sum(), equity, {}, trades, Counter(), 1.0)


class RandomPolicy:
    def __init__(self, times, trades, seed):
        self.orders = defaultdict(dict)
        rng = np.random.default_rng(seed)
        for symbol in sorted({trade["symbol"] for trade in trades}):
            candidates = [t for t in trades if t["symbol"] == symbol]
            candidates = [candidates[i] for i in rng.permutation(len(candidates))]
            durations = np.array([max(1, trade["holding_bars"]) for trade in candidates])
            # Reserve one known-flat bar between episodes; the remainder is random empty time.
            remaining = len(times) - 2 - durations.sum() - len(candidates) + 1
            if remaining < 0:
                raise ValueError("Matched schedules did not fit inside the development window")
            spacing = rng.multinomial(remaining, rng.dirichlet(np.ones(len(candidates) + 1)))
            start = 1 + spacing[0]
            for j, (trade, duration) in enumerate(zip(candidates, durations, strict=True)):
                signed = (1 if trade["side"] == "long" else -1) * trade["mean_weight"]
                self.orders[int(times[start - 1])][symbol] = Target(weight=signed, rebalance_band=0.0)
                end = start + duration
                self.orders[int(times[end - 1])][symbol] = Target(weight=0.0)
                start = end + 1 + spacing[j + 1]
        self.event_times = set(self.orders)

    def targets(self, close_ms, positions):
        return self.orders[close_ms]

    def stopped(self, symbol, direction):
        pass


def monte_carlo(tape, winning_replay, seeds=100):
    results = []
    for seed in range(seeds):
        policy = RandomPolicy(tape.closes, winning_replay.trades, seed)
        replay = simulate_targets(tape, policy, capital=winning_replay.capital)
        results.append(summary(replay))
        if (seed + 1) % 25 == 0:
            print(f"Random control completed {seed + 1}/{seeds} seeds", flush=True)
    return percentiles(results), results
