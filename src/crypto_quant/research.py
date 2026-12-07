"""Orchestrate the preregistered Phase 1 runs and standalone results."""
import json
import math
import platform

import numpy as np
import pandas as pd

from .analytics import block_bootstrap, breakouts, cost_attribution, deflated_sharpe, metrics, random_control, yearly
from .benchmarks import passive
from .config import DEV_CUTOFF_UTC, DEV_START_UTC, ROOT
from .data_collector import atomic_bytes, sha256
from .data_quality import load_market
from .engine import E1, EXITS, Tape, simulate
from .pattern_db import export
from .reporting import render
from .strategy_snr import generate


def serializable(value):
    if isinstance(value, dict):
        return {str(key): serializable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [serializable(item) for item in value]
    if isinstance(value, (np.integer, np.bool_)):
        return value.item()
    if isinstance(value, (float, np.floating)) and not math.isfinite(value):
        return "Infinity" if value > 0 else "-Infinity" if value < 0 else None
    return value


def run(config):
    market = load_market()
    tape = Tape(market, config)
    groups = []
    intraday = []
    macro = []
    for symbol, data in market.items():
        group = generate(symbol, data, config)
        groups.append(group)
        macro.extend(setup for setup in group.setups if setup.macro_eligible)
        intraday.extend(setup for setup, row in zip(group.setups, group.features, strict=True) if row["intraday_eligible"])
        print(f"{symbol}: {len(group.setups)} structural setups, {sum(s.macro_eligible for s in group.setups)} macro-qualified",
              flush=True)
    exits = simulate(tape, macro, config)
    intracase = simulate(tape, intraday, config, variants=(E1,))[E1]
    replays = {"B0_BTC": passive(tape, ("BTCUSDT",), config), "B1_EW": passive(tape, config.symbols, config),
               **exits, "SNR_IntradayOnly": intracase}
    plans = {name: macro for name in EXITS}
    plans.update({"B0_BTC": [], "B1_EW": [], "SNR_IntradayOnly": intraday})
    identities = [[(row["trade_id"], row["fill_ms"], row["entry_notional"]) for row in item.trades]
                  for item in exits.values()]
    if not all(sorted(series) == sorted(identities[0]) for series in identities):
        raise AssertionError("Exit ablation entry cohorts differ")
    main_metrics = {name: metrics(replay) for name, replay in replays.items()}
    stress = {"Stop 5 bps (E1)": exits[E1]}
    for bps in (10, 20):
        stress[f"Stop {bps} bps (E1)"] = simulate(tape, macro, config, slippage=bps / 10_000)[E1]
    stress["Taker-Everywhere (E1)"] = simulate(tape, macro, config, taker_only=True)[E1]
    stress["300 USDT pilot (E1)"] = simulate(tape, macro, config, capital=config.pilot_capital)[E1]
    stress_metrics = {name: metrics(replay) for name, replay in stress.items()}

    print("Running the 100-seed randomized control and daily block bootstrap", flush=True)
    randomized = random_control(tape, macro, config, main_metrics[E1])
    bootstrap = {name: block_bootstrap(replays[name], config) for name in [*EXITS, "SNR_IntradayOnly"]}
    dsr = deflated_sharpe({name: replays[name] for name in [*EXITS, "SNR_IntradayOnly"]})

    print("Exporting independent setup outcomes and validating pattern keys", flush=True)
    patterns, hashes = export(groups, tape, exits[E1], config, ROOT / "data" / "processed")
    inputs = ROOT / "data" / "processed" / "input_sha256.json"
    payload = {
        "development_window_utc": {"start": DEV_START_UTC, "last_second": DEV_CUTOFF_UTC},
        "runtime": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__},
        "configuration": vars(config), "input_manifest_sha256": sha256(inputs.read_bytes()),
        "raw_manifest_sha256": sha256((ROOT / "data" / "raw" / "sha256_manifest.json").read_bytes()),
        "pattern_database": {
            "setups": len(patterns), "standalone_fills": int(patterns.filled.sum()),
            "standalone_net_wins": int(patterns.e1_is_win_net.eq(True).sum()),
            "portfolio_e1_fills": int(patterns.portfolio_e1_filled.sum()),
            "rows_by_symbol": {symbol: int(n) for symbol, n in patterns.groupby("symbol").size().items()},
            "tensor_shape": [len(patterns), 30, 8], "sha256": hashes,
        },
        "funnel": {symbol: dict(group.counts) for symbol, group in zip(market, groups, strict=True)},
        "main": main_metrics, "random_control": randomized, "stress": stress_metrics,
        "attribution": {name: cost_attribution(replay.trades) for name, replay in replays.items()},
        "yearly": {name: yearly(replay) for name, replay in replays.items()},
        "segments": {name: breakouts(plans[name], replay.trades) for name, replay in replays.items()},
        "block_bootstrap_95": bootstrap, "deflated_sharpe": dsr,
    }
    output = ROOT / "artifacts" / "development"
    markdown = render(payload)
    atomic_bytes(output / "phase1_snr_report.md", (markdown + "\n").encode("utf-8-sig"))
    atomic_bytes(output / "phase1_snr_metrics.json",
                 (json.dumps(serializable(payload), indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode())
    print(f"Phase 1 complete. {len(patterns)} setup rows; {main_metrics[E1]['closed_trades']} closed E1 portfolio trades.",
          flush=True)
