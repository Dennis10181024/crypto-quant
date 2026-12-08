"""Phase 1.6 fixed regime research on verified 2020–2024 inputs."""
import argparse
from dataclasses import replace
import json

import pandas as pd

from .analytics import block_bootstrap, cost_attribution, deflated_sharpe, percentiles
from .benchmarks import passive
from .config import DEV_CUTOFF_UTC, DEV_START_UTC, ROOT, guard_range, load_settings
from .data_collector import atomic_bytes, sha256
from .data_quality import load_market
from .engine import Tape
from .phase15 import phase1_replays
from .phase15_analysis import RandomPolicy, spot_proxy, summary
from .phase16_analysis import distribution, regime_distribution, rolling_windows, stratify
from .regime_detector import open_regime, prepare_daily
from .regime_replay import btc_benchmark_attribution, replay, select_window
from .research import serializable
from .strategies.regime_adaptive import VARIANTS, RegimePolicy, prepare_four_hour, rows_by_close
from .strategies.snr_1h_confirm import SNRPolicy, T3, hourly_setups
from .strategies.trend_strategies import T1_LO, T1_LS, T2_LO, T2_LS, TrendPolicy, daily_features, daily_rollup
from .trend_engine import simulate_targets

B0 = "B0_BTC_Perp"
SPOT = "B0_BTC_Spot"
REFERENCES = (T2_LO, T2_LS, B0, SPOT)
WINDOW_RUNS = (*VARIANTS, T2_LO, B0)
START = pd.Timestamp(DEV_START_UTC)
END = pd.Timestamp(DEV_CUTOFF_UTC).normalize() + pd.Timedelta(days=1)


def date(value):
    return pd.Timestamp(value, tz="UTC")


class Study:
    def __init__(self, market, config):
        self.market = market
        self.config = config
        self.tape = Tape(market, config)
        self.daily = prepare_daily(market)
        self.four = prepare_four_hour(market, self.daily)
        self.four_rows = rows_by_close(self.four)
        self.open_labels = {symbol: open_regime(table, self.tape.times) for symbol, table in self.daily.items()}

    def simulate(self, name, capital=None, bps=10, start=None, end=None, audited=False):
        capital = self.config.capital if capital is None else capital
        tape, seeded = self.tape, False
        is_full = start is None and end is None
        if not is_full:
            if start is None or end is None:
                raise ValueError("A cold-start replay requires both dates")
            tape, seeded = select_window(tape, start, end, signal_warmup=name not in (B0, SPOT))
        if name == B0:
            result = passive(tape, ("BTCUSDT",), replace(self.config, capital=capital))
            return result, btc_benchmark_attribution(tape, result) if audited else None
        if name == SPOT:
            result = spot_proxy(tape, ("BTCUSDT",), capital)
            return result, btc_benchmark_attribution(tape, result, spot=True) if audited else None
        if name in VARIANTS:
            policy = RegimePolicy(name, self.four_rows, tape.times)
        elif name in (T2_LO, T2_LS):
            frames = {symbol: frame.loc[frame.close_ms.between(tape.closes[0], tape.closes[-1])]
                      for symbol, frame in self.four.items()}
            policy = TrendPolicy(name, frames)
        else:
            raise ValueError(f"Unknown study variant {name}")
        labels = self.open_labels if is_full else {
            symbol: open_regime(frame, tape.times) for symbol, frame in self.daily.items()
        }
        return replay(tape, policy, self.config, capital=capital, slippage=bps / 10_000,
                      regime_at_open=labels, audited=audited, seeded=seeded)

    def baselines_for_dsr(self, full):
        past_phase1 = phase1_replays(self.market, self.tape, self.config)
        daily = {s: daily_features(daily_rollup(data["15m"]), data["funding"]) for s, data in self.market.items()}
        past_phase15 = {name: simulate_targets(self.tape, TrendPolicy(name, daily)) for name in (T1_LS, T1_LO)}
        snr = SNRPolicy({s: hourly_setups(data) for s, data in self.market.items()})
        past_phase15.update({T2_LO: full[T2_LO], T2_LS: full[T2_LS], T3: simulate_targets(self.tape, snr)})
        return {**past_phase1, **past_phase15}


def matched_control(study, reference, baseline_return):
    tape = study.tape
    records, subgroups, costs = [], [], []
    for seed in range(100):
        schedule = RandomPolicy(tape.closes, reference.trades, seed)
        random, accrued = replay(tape, schedule, study.config, audited=True)
        records.append(summary(random))
        subgroups.append(stratify(random, accrued, study.open_labels))
        costs.append(cost_attribution(random.trades))
        if (seed + 1) % 25 == 0:
            print(f"Random control {seed + 1}/100", flush=True)
    exceedances = sum(row["net_return"] >= baseline_return for row in records)
    return {"per_seed": records, "distribution": percentiles(records), "regimes": percentiles(subgroups),
            "costs": percentiles(costs),
            "p_upper": (1 + exceedances) / 101, "exceedances": exceedances}


def fresh_windows(study, phases):
    result = {}
    for label, (start, end) in phases.items():
        print(f"Independent cold starts: {label}", flush=True)
        runs = {name: {capital: summary(study.simulate(name, capital=capital, start=start, end=end)[0])
                       for capital in (1000, 300)} for name in WINDOW_RUNS}
        result[label] = {"start": start.date().isoformat(),
                         "last_day": (end - pd.Timedelta(days=1)).date().isoformat(), "runs": runs}
    return result


def monthly_study(study):
    dates = pd.date_range(START, END, inclusive="left", freq="MS")
    rows = []
    for start in dates:
        horizons = {}
        for horizon in (90, 180):
            stop = start + pd.Timedelta(days=horizon)
            if stop <= END:
                horizons[horizon] = {name: summary(study.simulate(
                    name, capital=300, start=start, end=stop)[0])["net_return"] for name in WINDOW_RUNS}
            else:
                horizons[horizon] = None
        trailing = {name: summary(study.simulate(
            name, capital=300, start=start, end=END)[0])["net_return"] for name in WINDOW_RUNS} if None in horizons.values() else None
        rows.append({"start": start.date().isoformat(), "horizons": horizons, "censored_to_dev_end": trailing,
                     "available_days": (END - start).days})
        if start.month == 12:
            print(f"Monthly fresh-cash starts through {start.year}-12 done", flush=True)
    complete = {name: {horizon: distribution([row["horizons"][horizon][name] for row in rows
                                               if row["horizons"][horizon] is not None])
                       for horizon in (90, 180)} for name in WINDOW_RUNS}
    return {"rows": rows, "complete_windows": complete}


def run():
    config = load_settings()
    study = Study(load_market(), config)
    full, by_regime = {}, {}
    for name in (*VARIANTS, *REFERENCES):
        full[name], accrual = study.simulate(name, audited=True)
        by_regime[name] = stratify(full[name], accrual, study.open_labels)
        print(f"Full history and reconciled attribution: {name}, {len(full[name].trades)} closed trades", flush=True)
    metrics = {name: summary(run) for name, run in full.items()}
    best_regime = max(VARIANTS, key=lambda variant: (metrics[variant]["net_return"], metrics[variant]["sharpe_365"]))
    candidate = best_regime if metrics[best_regime]["net_return"] > metrics[T2_LO]["net_return"] else T2_LO
    prior = study.baselines_for_dsr(full)
    cumulative = deflated_sharpe({**prior, **{name: full[name] for name in VARIANTS}})
    if cumulative["trials"] != 12:
        raise ValueError("DSR must include nine fixed baselines and three new variants")
    stress = {}
    for name in (*VARIANTS, T2_LO, T2_LS):
        stress[name] = {bps: metrics[name] if bps == 10 else summary(study.simulate(name, bps=bps)[0])
                        for bps in (5, 10, 20)}
        stress[name]["pilot"] = summary(study.simulate(name, capital=300)[0])
    cold = fresh_windows(study, {
        "2021_peak_to_2022_bear_end": (date("2021-11-10"), date("2023-01-01")),
        "2023_sideways_grind": (date("2023-04-01"), date("2023-10-16")),
    })
    monthly = monthly_study(study)
    matched = matched_control(study, full[best_regime], metrics[best_regime]["net_return"])
    output = {
        "window_utc": {"first": START.date().isoformat(), "last": (END - pd.Timedelta(days=1)).date().isoformat()},
        "input_manifest_sha256": sha256((ROOT / "data" / "processed" / "input_sha256.json").read_bytes()),
        "phase15_commit": "e77269ac15e19647cfbd2eee850e32311aede063",
        "main": metrics, "costs": {name: cost_attribution(run.trades) for name, run in full.items()},
        "regimes": by_regime, "detector": {symbol: regime_distribution(days) for symbol, days in study.daily.items()},
        "best_regime": best_regime, "recommended_candidate": candidate, "random": matched,
        "cold_starts": cold, "monthly": monthly, "slippage_and_pilot": stress,
        "rolling": {name: rolling_windows(full[name]) for name in WINDOW_RUNS},
        "bootstrap": {name: block_bootstrap(full[name], config) for name in (*VARIANTS, T2_LO, T2_LS)},
        "cumulative_dsr": cumulative,
    }
    artifacts = ROOT / "artifacts" / "development"
    atomic_bytes(artifacts / "phase16_metrics.json",
                 (json.dumps(serializable(output), ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))
    from .phase16_report import render
    atomic_bytes(artifacts / "phase16_regime_report.md", (render(output) + "\n").encode("utf-8-sig"))
    print(f"Phase 1.6 complete. Single development recommendation: {candidate}", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default=DEV_START_UTC)
    parser.add_argument("--end", default=DEV_CUTOFF_UTC)
    args = parser.parse_args(argv)
    if guard_range(args.start, args.end) != guard_range(DEV_START_UTC, DEV_CUTOFF_UTC):
        parser.error("Phase 1.6 uses the complete fixed development window")
    run()


if __name__ == "__main__":
    main()
