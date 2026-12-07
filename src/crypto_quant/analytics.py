"""Equity, trade-id metrics, causal random controls and time-block uncertainty."""
from collections import Counter
from dataclasses import replace
from math import ceil, e, sqrt

import numpy as np
import pandas as pd
from scipy.stats import kurtosis, norm, skew

from .config import BAR_MS
from .engine import E1, Replay, simulate

DAY_MS = 96 * BAR_MS
YEAR_DAYS = 365


def ratio(numerator, denominator):
    return float(numerator / denominator) if denominator else (float("inf") if numerator > 0 else None)


def _mean(values):
    return float(np.mean(values)) if len(values) else None


def trade_metrics(trades):
    trades = sorted(trades, key=lambda row: (row["exit_ms"], row.get("exit_phase") == "close", row["trade_id"]))
    net = np.array([row["net_pnl_usdt"] for row in trades], dtype=float)
    r = np.array([row["net_r_multiple"] if row["net_r_multiple"] is not None else np.nan for row in trades])
    wins = net > 0
    losses = net < 0
    flat = net == 0
    finite = np.isfinite(r)
    streak, longest = 0, 0
    for loss in losses:
        streak = streak + 1 if loss else 0
        longest = max(longest, streak)
    average_win = _mean(r[wins & finite])
    average_loss = _mean(r[losses & finite])
    return {
        "closed_trades": len(net), "wins": int(wins.sum()), "breakeven": int(flat.sum()), "losses": int(losses.sum()),
        "win_rate": _mean(wins), "breakeven_rate": _mean(flat), "loss_rate": _mean(losses),
        "avg_win_r": average_win, "avg_loss_r": average_loss,
        "payoff_ratio": abs(average_win / average_loss) if average_win is not None and average_loss else None,
        "expectancy_r": _mean(r[finite]), "expectancy_usdt": _mean(net),
        "profit_factor": ratio(net[wins].sum(), -net[losses].sum()),
        "max_consecutive_losses": longest, "net_pnl_usdt": float(net.sum()),
        "holding_bars": sum(row["holding_bars"] for row in trades),
    }


def daily_returns(times, equity, capital):
    day_ends = np.r_[np.diff(times // DAY_MS).astype(bool), True]
    levels = np.r_[capital, equity[day_ends]]
    return np.diff(levels) / levels[:-1]


def sharpe(returns):
    std = np.std(returns, ddof=1) if len(returns) > 1 else 0
    return float(sqrt(YEAR_DAYS) * np.mean(returns) / std) if std else None


def equity_metrics(times, equity, gross, capital, gross_capital):
    if not len(equity):
        return {}
    passed = (times[-1] // DAY_MS - times[0] // DAY_MS + 1) / YEAR_DAYS
    returns = daily_returns(times, equity, capital)
    curve = np.r_[capital, equity]
    mdd = float(np.max(1 - curve / np.maximum.accumulate(curve)))
    cagr = float((equity[-1] / capital) ** (1 / passed) - 1)
    downside = np.sqrt(np.mean(np.minimum(returns, 0) ** 2))
    return {
        "net_return": float(equity[-1] / capital - 1),
        "gross_return": float(gross[-1] / gross_capital - 1),
        "cagr": cagr, "mdd": mdd, "sharpe_365": sharpe(returns),
        "sortino": ratio(sqrt(YEAR_DAYS) * np.mean(returns), downside),
        "calmar": ratio(cagr, mdd),
    }


def metrics(replay):
    total = replay.counts["setups"]
    filled = replay.counts["filled"]
    return {
        **equity_metrics(replay.times, replay.equity, replay.gross_equity, replay.capital, replay.capital),
        **trade_metrics(replay.trades),
        "total_setups": total, "fills": filled, "fill_rate": filled / total if total else None,
        "exposure_bars_equiv": float(np.sum(replay.gross_notional / replay.capital)),
        "max_close_leverage": replay.max_close_leverage,
        "min_entry_notional": min((row["entry_notional"] for row in replay.trades), default=None),
        "leverage_exits": sum(row["exit_reason"] == "leverage_exit" for row in replay.trades),
        "liquidations": sum(row["exit_reason"] == "liquidation" for row in replay.trades),
        "order_counts": dict(replay.counts),
    }


def cost_attribution(trades):
    keys = ("gross_pnl_usdt", "maker_fees", "taker_fees", "slippage_cost", "funding_pnl", "insurance_credit", "net_pnl_usdt")
    return {
        name: {key: sum(row[key] for row in trades if name == "all" or row["side"] == name) for key in keys}
        for name in ("all", "long", "short")
    }


def yearly(replay):
    years = pd.to_datetime(replay.times, unit="ms", utc=True).year
    result = {}
    for year in range(2020, 2025):
        indices = np.flatnonzero(years == year)
        start = indices[0]
        prior = replay.equity[start - 1] if start else replay.capital
        prior_gross = replay.gross_equity[start - 1] if start else replay.capital
        trades = [row for row in replay.trades if pd.Timestamp(row["exit_ms"], unit="ms", tz="UTC").year == year]
        result[str(year)] = {
            **equity_metrics(replay.times[indices], replay.equity[indices], replay.gross_equity[indices], prior, prior_gross),
            **trade_metrics(trades),
        }
    return result


def breakouts(setups, trades):
    """Group opportunity and fills by signal time; group PnL by that same cohort."""
    classifiers = {
        "side": lambda ts, side: side,
        "session": lambda ts, side: ("Asia" if ts.hour < 8 else "London" if ts.hour < 13 else
                                     "US Open" if ts.hour < 21 else "Late Night"),
        "weekpart": lambda ts, side: "Weekend" if ts.dayofweek >= 5 else "Weekday",
        "weekend_day": lambda ts, side: ("Saturday" if ts.dayofweek == 5 else
                                         "Sunday" if ts.dayofweek == 6 else "Weekday"),
        "hour_utc": lambda ts, side: f"{ts.hour:02d}",
    }
    opportunity = [(setup.signal_ms, "long" if setup.side == 1 else "short") for setup in setups]
    if not opportunity:
        opportunity = [(row["signal_ms"], row["side"]) for row in trades]
    result = {}
    for name, classify in classifiers.items():
        group = lambda ms, side: classify(pd.Timestamp(ms, unit="ms", tz="UTC"), side)
        counts = Counter(group(ms, side) for ms, side in opportunity)
        buckets = {key: [] for key in counts}
        for trade in trades:
            buckets[group(trade["signal_ms"], trade["side"])].append(trade)
        result[name] = {key: {**trade_metrics(items), "total_setups": counts[key],
                              "fill_rate": len(items) / counts[key]} for key, items in buckets.items()}
    return result


def _strata(times):
    stamps = pd.to_datetime(times, unit="ms", utc=True)
    hours = stamps.hour.to_numpy()
    session = np.searchsorted([8, 13, 21], hours, side="right")
    weekend = (stamps.dayofweek >= 5).astype(int)
    return (stamps.year.to_numpy() - 2020) * 8 + session * 2 + weekend


def _random_templates(tape, setups):
    strata = _strata(tape.closes)
    templates = {}
    for setup in setups:
        key = setup.symbol, int(strata[setup.signal_idx])
        if key not in templates:
            pool = np.flatnonzero((strata == key[1]) & (np.arange(len(strata)) < len(strata) - 1))
            templates[key] = pool
    return strata, templates


def random_control(tape, setups, config, baseline):
    strata, pools = _random_templates(tape, setups)
    runs = []
    segments = []
    for seed in range(config.random_seeds):
        rng = np.random.default_rng(seed)
        sample = []
        used = set()
        for template in sorted(setups, key=lambda setup: (setup.signal_ms, setup.symbol)):
            pool = pools[template.symbol, strata[template.signal_idx]]
            future = pool[np.searchsorted(pool, template.signal_idx, side="right"):]
            free = [index for index in future if (template.symbol, index) not in used]
            if not len(free):
                continue
            index = int(rng.choice(free))
            used.add((template.symbol, index))
            actual_close = tape.fields[template.symbol][3][template.signal_idx]
            random_close = tape.fields[template.symbol][3][index]
            if not np.isfinite(random_close):
                continue
            scale = random_close / actual_close
            sample.append(replace(template, setup_id=f"random-{seed}-{template.setup_id}", signal_idx=index,
                                  signal_ms=int(tape.closes[index]), entry=template.entry * scale,
                                  stop=template.stop * scale, extreme=template.extreme * scale, atr=template.atr * scale))
        random = simulate(tape, sample, config, variants=(E1,))[E1]
        result = metrics(random)
        exposure = result["exposure_bars_equiv"]
        target = baseline["exposure_bars_equiv"]
        result["net_return_matched_exposure"] = (
            float(np.expm1(np.log1p(result["net_return"]) * (target / exposure))) if exposure else None
        )
        runs.append({"seed": seed, **result})
        segments.append({"yearly": yearly(random), "segments": breakouts(sample, random.trades),
                         "cost_attribution": cost_attribution(random.trades)})
    observed = baseline["net_return"]
    comparable = [run["net_return_matched_exposure"] for run in runs if run["net_return_matched_exposure"] is not None]
    return {
        "distributions": percentiles([{key: value for key, value in run.items() if key not in {"seed", "order_counts"}}
                                      for run in runs]),
        "breakdown_distributions": percentiles(segments),
        "per_seed": runs,
        "upper_tail_net_return_matched_exposure": (1 + sum(value >= observed for value in comparable)) / (1 + len(comparable)),
    }


def percentiles(rows):
    results = {}
    for key in sorted(set().union(*(row.keys() for row in rows))):
        values = [row[key] for row in rows if row.get(key) is not None]
        if values and isinstance(values[0], dict):
            results[key] = percentiles(values)
            continue
        # Keep infinite profit factors in the ordered distribution without interpolating across infinity.
        ordered = np.sort(values)
        results[key] = {"valid": len(ordered), **{
            f"p{q}": float(ordered[max(0, ceil(q * len(ordered) / 100) - 1)]) if len(ordered) else None
            for q in (50, 90, 95)
        }}
    return results


def block_bootstrap(replay, config):
    returns = daily_returns(replay.times, replay.equity, replay.capital)
    n = len(returns)
    starts = np.random.default_rng(8675309).integers(0, n, size=(config.bootstrap_draws, ceil(n / config.bootstrap_days)))
    indices = (starts[:, :, None] + np.arange(config.bootstrap_days)) % n
    indices = indices.reshape(config.bootstrap_draws, -1)[:, :n]
    daily_r = np.zeros(n)
    daily_usdt = np.zeros(n)
    trade_counts = np.zeros(n)
    origin_day = replay.times[0] // DAY_MS
    for row in replay.trades:
        day = row["exit_ms"] // DAY_MS - origin_day
        daily_r[day] += row["net_r_multiple"]
        daily_usdt[day] += row["net_pnl_usdt"]
        trade_counts[day] += 1
    sampled = returns[indices]
    totals = trade_counts[indices].sum(axis=1)
    tradable = indices[totals > 0]
    std = sampled.std(axis=1, ddof=1)
    variants = {
        "net_return": np.expm1(np.log1p(sampled).sum(axis=1)),
        "sharpe_365": sqrt(YEAR_DAYS) * sampled[std > 0].mean(axis=1) / std[std > 0],
        "expectancy_r": daily_r[tradable].sum(axis=1) / totals[totals > 0],
        "expectancy_usdt": daily_usdt[tradable].sum(axis=1) / totals[totals > 0],
    }
    return {key: {"lower_95": float(np.quantile(values, 0.025)) if len(values) else None,
                  "upper_95": float(np.quantile(values, 0.975)) if len(values) else None,
                  "valid": len(values)} for key, values in variants.items()}


def deflated_sharpe(replays):
    returns = [daily_returns(r.times, r.equity, r.capital) for r in replays.values()]
    ratios = np.array([sharpe(item) for item in returns], dtype=float) / sqrt(YEAR_DAYS)
    finite = ratios[np.isfinite(ratios)]
    n = len(finite)
    if n < 2:
        return {}
    gamma = float(np.euler_gamma)
    hurdle = float(finite.std(ddof=1) * ((1 - gamma) * norm.ppf(1 - 1 / n) + gamma * norm.ppf(1 - 1 / (n * e))))
    result = {}
    for name, raw, sr in zip(replays, returns, ratios, strict=True):
        if not np.isfinite(sr):
            result[name] = None
            continue
        moment = 1 - skew(raw, bias=False) * sr + (kurtosis(raw, fisher=False, bias=False) - 1) * sr ** 2 / 4
        result[name] = float(norm.cdf((sr - hurdle) * sqrt(len(raw) - 1) / sqrt(moment)))
    return {"trials": n, "hurdle_sharpe_daily": hurdle, "probability": result}
