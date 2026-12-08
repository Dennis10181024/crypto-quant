"""Replay all fixed Phase 1.5 variants using only processed development data."""
import argparse
from collections import Counter
from time import perf_counter

from .analytics import block_bootstrap, cost_attribution, deflated_sharpe
from .benchmarks import passive
from .config import DEV_CUTOFF_UTC, DEV_START_UTC, ROOT, guard_range, load_settings
from .data_collector import atomic_bytes, sha256
from .data_quality import load_market
from .engine import E1, Tape, simulate
from .phase15_analysis import monte_carlo, spot_proxy, summary, yearly_breakdown
from .phase15_report import render
from .strategies.snr_1h_confirm import SNRPolicy, T3, hourly_setups
from .strategies.trend_strategies import TREND, TrendPolicy, daily_features, daily_rollup, four_hour_features
from .strategy_snr import generate
from .trend_engine import simulate_targets


def phase1_replays(market, tape, config):
    macro = []
    intraday = []
    for symbol, inputs in market.items():
        group = generate(symbol, inputs, config)
        macro.extend(s for s in group.setups if s.macro_eligible)
        intraday.extend(s for s, row in zip(group.setups, group.features, strict=True) if row["intraday_eligible"])
    return {**simulate(tape, macro, config),
            "SNR_IntradayOnly": simulate(tape, intraday, config, variants=(E1,))[E1]}


def gates(row, stress, yearly, random_p90):
    years_positive = sum(m["expectancy_usdt"] is not None and m["expectancy_usdt"] > 0 for m in yearly.values())
    bear = yearly[2022]["net_return"] >= 0 and yearly[2022]["mdd"] <= 0.25
    return {
        "PF ≥ 1.35": row["profit_factor"] is not None and row["profit_factor"] >= 1.35,
        "Sharpe ≥ 1.20": row["sharpe_365"] is not None and row["sharpe_365"] >= 1.20,
        "MDD ≤ 25%": row["mdd"] <= 0.25,
        "Beats Random p90": row["net_return"] > random_p90,
        "Survives 20 bps": stress["net_return"] > 0 and stress["expectancy_usdt"] is not None and stress["expectancy_usdt"] > 0,
        "4 positive years or 2022 defense": years_positive >= 4 or bear,
        "years_positive": years_positive,
        "bear_defense": bear,
    }


def rank(row):
    return (row["sharpe_365"] if row["sharpe_365"] is not None else -float("inf"), row["net_return"])


def run():
    config = load_settings()
    market = load_market()
    tape = Tape(market, config)
    daily = {symbol: daily_rollup(data["15m"]) for symbol, data in market.items()}
    if not all(len(d) == 1827 and d.available.all() for d in daily.values()):
        raise ValueError("The verified reference input is missing a complete development UTC day")
    daily_data = {symbol: daily_features(daily[symbol], data["funding"]) for symbol, data in market.items()}
    four = {symbol: four_hour_features(data["4h"], data["funding"]) for symbol, data in market.items()}
    snr = {symbol: hourly_setups(data) for symbol, data in market.items()}
    variants = (*TREND, T3)

    def replay(name, capital=1000, slippage=0.0010, funding_guard=True):
        if name == T3:
            policy = SNRPolicy(snr)
        else:
            policy = TrendPolicy(name, daily_data if name.startswith("T1") else four, guard=funding_guard)
        return simulate_targets(tape, policy, capital, slippage, config.maintenance_margin)

    strategies = {}
    for name in variants:
        start = perf_counter()
        strategies[name] = replay(name)
        print(f"{name}: {len(strategies[name].trades)} closed episodes ({perf_counter() - start:.1f}s)", flush=True)
    benchmarks = {
        "B0_BTC_Perp": passive(tape, ("BTCUSDT",), config),
        "B1_EW_Perp": passive(tape, config.symbols, config),
        "B0_BTC_Spot": spot_proxy(tape, ("BTCUSDT",), config.capital),
        "B1_EW_Spot": spot_proxy(tape, config.symbols, config.capital),
    }
    runs = {**benchmarks, **strategies}
    main = {name: summary(run) for name, run in runs.items()}
    winning_trend = max(TREND, key=lambda name: rank(main[name]))

    stress = {}
    for name in variants:
        stress[name] = {5: summary(replay(name, slippage=0.0005)), 10: main[name],
                        20: summary(replay(name, slippage=0.0020)), "pilot": summary(replay(name, capital=300))}
        for row in stress[name].values():
            if row["max_gross"] > 1 + 1e-9 or (row["min_order_usdt"] is not None and row["min_order_usdt"] < 10 - 1e-9):
                raise AssertionError("Pilot or stress replay breached the simulated gross cap or order minimum")
    years = {name: yearly_breakdown(run) for name, run in runs.items()}
    bootstrap = {name: block_bootstrap(run, config) for name, run in strategies.items()}
    prior = phase1_replays(market, tape, config)
    dsr1, dsr15, dsr9 = (deflated_sharpe(replays) for replays in (prior, strategies, {**prior, **strategies}))
    if (dsr1["trials"], dsr15["trials"], dsr9["trials"]) != (4, 5, 9):
        raise ValueError("Unexpected DSR trial accounting")
    unthrottled = {name: replay(name, funding_guard=False) for name in TREND}
    print(f"Running conditional random schedules for {winning_trend}", flush=True)
    control, seeds = monte_carlo(tape, strategies[winning_trend])
    random_p90 = control["net_return"]["p90"]
    checks = {name: gates(main[name], stress[name][20], years[name], random_p90) for name in variants}
    passing = [name for name, row in checks.items() if all(value for key, value in row.items()
                                                           if key not in ("years_positive", "bear_defense"))]
    ranked = max(variants, key=lambda name: rank(main[name]))
    choice = max(passing, key=lambda name: rank(main[name])) if passing else ranked
    payload = {
        "main": main, "strategy_names": variants, "costs": {name: cost_attribution(run.trades) for name, run in runs.items()},
        "yearly": years, "stress": stress, "bootstrap": bootstrap, "dsrs": (dsr1, dsr15, dsr9), "checks": checks,
        "unthrottled": {name: {"metrics": summary(run), "attribution": cost_attribution(run.trades)}
                        for name, run in unthrottled.items()},
        "winner_trend": winning_trend, "ranked_best": ranked, "choice": choice, "passing": passing, "random": control,
        "upper_tail": (1 + sum(row["net_return"] >= main[winning_trend]["net_return"] for row in seeds)) / (1 + len(seeds)),
        "snr_funnel": {symbol: record[2] for symbol, record in snr.items()},
        "order_counts": {name: dict(run.counts) for name, run in strategies.items()},
        "config_hash": sha256((ROOT / "configs" / "phase1_snr.yaml").read_bytes()),
        "input_hash": sha256((ROOT / "data" / "processed" / "input_sha256.json").read_bytes()),
    }
    path = ROOT / "artifacts" / "development" / "phase15_strategy_report.md"
    atomic_bytes(path, (render(payload) + "\n").encode("utf-8-sig"))
    print(f"Phase 1.5 complete ({'GO' if passing else 'NO-GO'}). Report at {path}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default=DEV_START_UTC)
    parser.add_argument("--end", default=DEV_CUTOFF_UTC)
    args = parser.parse_args(argv)
    start, end = guard_range(args.start, args.end)
    if (start, end) != guard_range(DEV_START_UTC, DEV_CUTOFF_UTC):
        parser.error("Phase 1.5 uses the complete fixed development window")
    run()


if __name__ == "__main__":
    main()
