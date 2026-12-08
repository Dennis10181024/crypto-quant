"""Run the preregistered one-shot Phase 2 replay against verified sealed inputs."""
import argparse
from dataclasses import asdict
import json

import numpy as np
import pandas as pd

from .analytics import DAY_MS, block_bootstrap, cost_attribution, equity_metrics, percentiles, trade_metrics
from .benchmarks import passive
from .config import BAR_MS, load_settings
from .data_collector import atomic_bytes
from .engine import Tape
from .oos_data import ARTIFACTS, load_verified
from .oos_protocol import authorize, digest
from .oos_replay import (FixedDirectives, RecordingPolicy, load_warmup, make_policy, prepare_features,
                         seed_tape, simulate, spot_data)
from .phase15_analysis import RandomPolicy, spot_proxy, summary
from .research import serializable
from .strategies.trend_strategies import T1_LO, T2_LO, T2_LS

RECEIPT = ARTIFACTS / "one_shot_receipt.json"
RESULT = ARTIFACTS / "final_oos_metrics.json"
REPORT = ARTIFACTS / "final_oos_report.md"
TRADES = ARTIFACTS / "t2_lo_oos_trades.csv"
PRIMARY = T2_LO
SPOT_LABELS = ("T2_Trend4H_LO_Spot", "T2_Trend4H_LO_Spot_BNB")


def encode(value):
    return (json.dumps(serializable(value), indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode()


def now():
    return pd.Timestamp.now(tz="UTC").isoformat()


def begin_attempt(path, lock, data_hash):
    attempt = {"status": "started", "utc_started": now(), "phase15_commit": lock.commit,
               "protocol_sha256": lock.sha256, "inputs_sha256": data_hash}
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("xb") as handle:
            handle.write(encode(attempt))
    except FileExistsError as exc:
        raise ValueError("The preregistered one-shot attempt is already recorded") from exc
    return attempt


def year_breakdown(replay):
    years = pd.to_datetime(replay.times, unit="ms", utc=True).year.to_numpy()
    trades = {year: [row for row in replay.trades if timestamp(row["exit_ms"]).year == year]
              for year in (2025, 2026)}
    rows = {}
    for year, items in trades.items():
        offsets = np.flatnonzero(years == year)
        if not len(offsets):
            continue
        start = offsets[0]
        opening = replay.equity[start - 1] if start else replay.capital
        gross_opening = replay.gross_equity[start - 1] if start else replay.capital
        rows[year] = {
            **equity_metrics(replay.times[offsets], replay.equity[offsets], replay.gross_equity[offsets],
                             opening, gross_opening), **trade_metrics(items), **cost_attribution(items)["all"],
        }
    return rows


def timestamp(value):
    return pd.Timestamp(value, unit="ms", tz="UTC")


def positive(row):
    expectancy = row["expectancy_usdt"]
    return row["net_return"] > 0 and expectancy is not None and expectancy > 0


def gates(primary, stressed, b0, random_p50, pilot):
    sharpe = primary["sharpe_365"]
    calmar = primary["calmar"]
    benchmark_calmar = b0["calmar"]
    return {
        "Net return and expectancy positive at 10 bps": positive(primary),
        "Net return and expectancy positive at 20 bps": positive(stressed),
        "MDD at or below 25%": primary["mdd"] <= 0.25,
        "Sharpe at least 0.80 or Calmar above BTC perpetual": ((sharpe is not None and sharpe >= 0.80)
            or (calmar is not None and benchmark_calmar is not None and calmar > benchmark_calmar)),
        "Net return beats random p50": primary["net_return"] > random_p50,
        "300 USDT order floor, leverage cap and zero liquidations": (pilot["liquidations"] == 0
            and pilot["max_gross"] <= 1.0 and pilot["min_order_usdt"] is not None and pilot["min_order_usdt"] >= 10.0),
    }


def by_symbol(replay):
    result = {}
    for symbol in ("BTCUSDT", "ETHUSDT"):
        items = [trade for trade in replay.trades if trade["symbol"] == symbol]
        result[symbol] = {**trade_metrics(items), **cost_attribution(items)["all"]}
    return result


def experiment(lock, market, warm, config):
    direct = {}
    tape = Tape(market, config)
    prepared = seed_tape(tape, lock)
    daily, four = prepare_features(warm, market, lock)
    spot = Tape(spot_data(market), config)
    spot_prepared = seed_tape(spot, lock)

    def trend(name, capital=1000, slip=0.0010, capture=False):
        policy = make_policy(name, daily, four)
        if capture:
            policy = RecordingPolicy(policy)
        result = simulate(lock, prepared, policy, capital, slip, config.maintenance_margin, seeded=True)
        if capture:
            direct.update(policy.recorded)
        return result

    primary = trend(PRIMARY, capture=True)
    if any(target.weight is not None and target.weight < 0 for row in direct.values() for target in row.values()):
        raise ValueError("The long-only primary produced a short directive")
    all_runs = {PRIMARY: primary, T2_LS: trend(T2_LS), T1_LO: trend(T1_LO),
                "B0_BTC_Perp": passive(tape, ("BTCUSDT",), config),
                "B1_EW_Perp": passive(tape, config.symbols, config),
                "B0_BTC_Spot_Actual": spot_proxy(spot, ("BTCUSDT",), config.capital),
                "B1_EW_Spot_Actual": spot_proxy(spot, config.symbols, config.capital)}
    for name, fee in zip(SPOT_LABELS, (0.0010, 0.00075), strict=True):
        all_runs[name] = simulate(lock, spot_prepared, FixedDirectives(direct), config.capital, 0.001,
                                  config.maintenance_margin, seeded=True, spot_fee=fee)
    stress_runs = {5: trend(PRIMARY, slip=0.0005), 10: primary, 20: trend(PRIMARY, slip=0.0020),
                   "pilot": trend(PRIMARY, capital=config.pilot_capital)}
    main = {name: summary(run) for name, run in all_runs.items()}
    stress = {key: summary(run) for key, run in stress_runs.items()}
    boot = block_bootstrap(primary, config)

    controls = []
    for seed in range(100):
        policy = RandomPolicy(tape.closes, primary.trades, seed)
        random = simulate(lock, tape, policy, config.capital, 0.001, config.maintenance_margin)
        controls.append(summary(random))
        if (seed + 1) % 25 == 0:
            print(f"OOS random control completed {seed + 1}/100 seeds", flush=True)
    dist = percentiles(controls)
    count = sum(item["net_return"] >= main[PRIMARY]["net_return"] for item in controls)
    check = gates(main[PRIMARY], stress[20], main["B0_BTC_Perp"], dist["net_return"]["p50"], stress["pilot"])
    attribution = {name: cost_attribution(run.trades) for name, run in all_runs.items()}
    transcript = []
    for trade in primary.trades:
        row = dict(trade)
        row["fill_time_utc"] = timestamp(trade["fill_ms"]).isoformat()
        exit_ms = trade["exit_ms"] + (BAR_MS - 1 if trade["exit_phase"] == "close" else 0)
        row["exit_time_utc"] = timestamp(exit_ms).isoformat()
        row["duration_hours"] = trade["holding_bars"] / 4
        transcript.append(row)
    transcript.sort(key=lambda row: (row["fill_ms"], row["symbol"]))
    holding = [row["duration_hours"] for row in transcript]
    days = (lock.end_ms - lock.start_ms) / DAY_MS
    total_orders = primary.counts["execution_orders"]
    terminal_orders = primary.counts["end_of_development"]
    policy_log = {str(time): {symbol: asdict(order) for symbol, order in targets.items()}
                  for time, targets in direct.items()}
    return ({
        "gates": check, "verdict": "GO" if all(check.values()) else "NO-GO", "main": main, "stress": stress,
        "random": {"distribution": dist, "upper_tail_numerator": count + 1, "denominator": 101,
                   "upper_tail": (count + 1) / 101, "per_seed": controls},
        "bootstrap": boot, "attribution": attribution,
        "years": {name: year_breakdown(run) for name, run in all_runs.items()},
        "symbols": {name: by_symbol(run) for name, run in all_runs.items()},
        "directive_sha256": digest(encode(policy_log)), "directive_bar_count": len(direct),
        "total_orders": total_orders, "terminal_orders": terminal_orders,
        "orders_month": (total_orders - terminal_orders) / (days / (365.2425 / 12)),
        "median_hours": float(np.median(holding)) if holding else None,
        "max_hours": max(holding, default=None), "consecutive_losses": main[PRIMARY]["max_consecutive_losses"],
        "order_counts": dict(primary.counts),
    }, transcript)


def evaluate(lock):
    if RECEIPT.exists():
        raise ValueError("The preregistered one-shot attempt is already recorded")
    config = load_settings()
    market, inputs = load_verified(lock)
    warm = load_warmup()
    attempt = begin_attempt(RECEIPT, lock, inputs)
    print("Started the preregistered one-shot evaluation", flush=True)
    try:
        results, trades = experiment(lock, market, warm, config)
        results.update({"phase15_commit": lock.commit, "protocol_sha256": lock.sha256, "input_sha256": inputs,
                        "start_utc": lock.start.isoformat(), "end_utc_exclusive": lock.end.isoformat()})
        ledger = pd.DataFrame(trades).to_csv(index=False).encode("utf-8-sig")
        atomic_bytes(TRADES, ledger)
        results["trade_ledger_sha256"] = digest(ledger)
        atomic_bytes(RESULT, encode(results))
        from .oos_report import render
        atomic_bytes(REPORT, (render(results, trades) + "\n").encode("utf-8-sig"))
    except Exception as failure:
        atomic_bytes(RECEIPT, encode({**attempt, "status": "failed", "utc_finished": now(),
                                     "error": f"{type(failure).__name__}: {failure}"}))
        raise
    files = {path.name: digest(path.read_bytes()) for path in (RESULT, REPORT, TRADES)}
    atomic_bytes(RECEIPT, encode({**attempt, "status": "completed", "utc_finished": now(), "outputs": files}))
    print(f"One-shot OOS completed. Verdict {results['verdict']}.", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-sealed-oos", action="store_true")
    args = parser.parse_args(argv)
    lock = authorize(args.allow_sealed_oos)
    evaluate(lock)


if __name__ == "__main__":
    main()
