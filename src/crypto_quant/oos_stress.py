"""Authorized diagnostics on the completed, independent Phase 2 OOS snapshot."""
import argparse
from dataclasses import replace
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd

from . import regime_replay, trend_engine
from .analytics import cost_attribution, percentiles
from .benchmarks import passive
from .config import BAR_MS, FUND_MS, ROOT, SYMBOLS, guard_timestamps, load_settings
from .data_collector import atomic_bytes
from .engine import Tape
from .oos_data import ARTIFACTS, PROCESSED, RAW, load_verified
from .oos_eval import encode
from .oos_protocol import authorize, digest
from .oos_replay import (WARM_START, FixedDirectives, RecordingPolicy, load_warmup, make_policy,
                         prepare_features, scoped, seed_tape, simulate, spot_data)
from .phase15_analysis import spot_proxy, summary
from .phase16_analysis import distribution, rolling_windows
from .regime_detector import daily_regimes, open_regime
from .strategies.regime_adaptive import R1, RegimePolicy, prepare_four_hour, rows_by_close
from .strategies.trend_strategies import T2_LO, daily_rollup

BTC = "BTCUSDT"
B0_PERP = "B0_BTC_Perp"
B0_SPOT = "B0_BTC_Spot_Actual"
SPOT = "T2_Trend4H_LO_Spot"
BNB = "T2_Trend4H_LO_Spot_BNB"
FEE_VARIANTS = (T2_LO, SPOT, BNB)
FULL_VARIANTS = (*FEE_VARIANTS, B0_PERP, B0_SPOT)
FIXED_START = pd.Timestamp("2025-10-01T00:00:00Z")
OCTOBER_END = FIXED_START + pd.offsets.MonthBegin()
PROTOCOL_CAPITAL = 1000
PILOT_CAPITAL = 300
HORIZONS = (90, 180)


def verified_snapshot(lock, latest_end, artifacts=ARTIFACTS, processed=PROCESSED, raw=RAW):
    """Verify the bundle and close-time coverage before replaying any audited positions."""
    if lock.end != latest_end:
        raise ValueError(f"Verified snapshot ends at {lock.end.isoformat()} exclusive. "
                         f"The requested cutoff is {latest_end.isoformat()} exclusive.")
    market, input_hash = load_verified(lock, output=processed, report=artifacts / "oos_data_quality.md")
    receipt = json.loads((artifacts / "one_shot_receipt.json").read_bytes())
    if (receipt["status"], receipt["protocol_sha256"], receipt["phase15_commit"], receipt["inputs_sha256"]) != (
            "completed", lock.sha256, lock.commit, input_hash):
        raise ValueError("The completed one-shot receipt does not match the verified OOS inputs")
    expected_outputs = {"final_oos_metrics.json", "final_oos_report.md", "t2_lo_oos_trades.csv"}
    if set(receipt["outputs"]) != expected_outputs:
        raise ValueError("The original one-shot output inventory is incomplete")
    original = {}
    for name, expected in receipt["outputs"].items():
        payload = (artifacts / name).read_bytes()
        if digest(payload) != expected:
            raise ValueError(f"Original one-shot output hash mismatch: {name}")
        if name == "final_oos_metrics.json":
            original = json.loads(payload)
    if original["start_utc"] != lock.start.isoformat() or original["end_utc_exclusive"] != lock.end.isoformat():
        raise ValueError("The original one-shot dates do not match the locked snapshot")
    input_manifest = json.loads((processed / "input_sha256.json").read_bytes())
    raw_manifest = (raw / "sha256_manifest.json").read_bytes()
    if digest(raw_manifest) != input_manifest["raw_manifest_sha256"]:
        raise ValueError("Raw OOS manifest hash mismatch")
    raw_spec = json.loads(raw_manifest)
    if raw_spec["protocol_sha256"] != lock.sha256:
        raise ValueError("Raw manifest does not belong to the locked test")
    verified, official = 0, 0
    root = raw.resolve()
    for source in raw_spec["sources"]:
        if "path" not in source:
            continue
        target = (raw / source["path"]).resolve()
        if not target.is_relative_to(root):
            raise ValueError("Invalid path in the raw OOS manifest")
        computed = digest(target.read_bytes())
        if computed != source["sha256"] or (source["official_sha256"] and computed != source["official_sha256"]):
            raise ValueError(f"Raw OOS SHA-256 mismatch: {source['path']}")
        verified += 1
        official += bool(source["official_sha256"])
    coverage = verified_grids(market, lock)
    return market, original, {"phase15_commit": lock.commit, "protocol_sha256": lock.sha256,
                              "processed_manifest_sha256": input_hash, "raw_manifest_sha256": digest(raw_manifest),
                              "source_records": len(raw_spec["sources"]), "raw_payloads_verified": verified,
                              "official_sidecars_verified": official, "coverage": coverage,
                              "original_artifacts_sha256": receipt["outputs"]}


def verified_grids(market, lock):
    expected = np.arange(lock.start_ms, lock.end_ms, BAR_MS, dtype=np.int64)
    funding_days = np.arange(lock.start_ms, lock.end_ms, FUND_MS, dtype=np.int64)
    coverage = {}
    for symbol in SYMBOLS:
        if any(not np.array_equal(market[symbol][tag].open_ms, expected)
               or not np.array_equal(market[symbol][tag].close_ms, expected + BAR_MS - 1)
               for tag in ("15m", "spot_15m")):
            raise ValueError(f"{symbol} candle grid does not match the verified input coverage")
        funding = market[symbol]["funding"]
        if not np.array_equal(funding.settlement_ms, funding_days):
            raise ValueError(f"{symbol} funding settlements do not cover the audited window")
        coverage[symbol] = {"futures_15m": len(expected), "mark_untradable_bars": int((~market[symbol]["15m"].available).sum()),
                            "spot_15m": len(expected), "spot_untradable_bars": int((~market[symbol]["spot_15m"].available).sum()),
                            "funding_8h": len(funding_days)}
    return coverage


def peak_close(btc):
    """Use the highest BTCUSDT futures 15m close in October UTC, breaking ties at the earliest close."""
    start = FIXED_START.value // 1_000_000
    end = OCTOBER_END.value // 1_000_000
    october = btc[(btc.close_ms >= start) & (btc.close_ms < end)]
    expected = np.arange(start, end, BAR_MS, dtype=np.int64) + BAR_MS - 1
    if not np.array_equal(october.close_ms, expected) or not np.isfinite(october.close.to_numpy()).all():
        raise ValueError("The exact October peak requires all BTCUSDT UTC 15m closes")
    selected = october.iloc[int(np.argmax(october.close.to_numpy()))]
    close_ms = int(selected.close_ms)
    return {"source": "Binance USDⓈ-M BTCUSDT trade 15m close", "ties": int(october.close.eq(selected.close).sum()),
            "close_utc": pd.Timestamp(close_ms, unit="ms", tz="UTC").isoformat(), "price": float(selected.close),
            "first_trade_open_utc": pd.Timestamp(close_ms + 1, unit="ms", tz="UTC").isoformat()}


def subwindow(lock, start, end):
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start.tzinfo is None or end.tzinfo is None:
        raise ValueError("Replay bounds require explicit UTC offsets")
    start, end = start.tz_convert("UTC"), end.tz_convert("UTC")
    if not lock.start <= start < end <= lock.end:
        raise ValueError("Replay would leave the authorized OOS window")
    if (start.value % (BAR_MS * 1_000_000)) or (end.value % (BAR_MS * 1_000_000)):
        raise ValueError("Replay bounds must fall on the UTC 15m opening grid")
    return replace(lock, start=start, end=end)


def slice_tape(tape, window):
    left, right = np.searchsorted(tape.times, [window.start_ms, window.end_ms])
    view = object.__new__(Tape)
    view.times, view.closes = tape.times[left:right], tape.closes[left:right]
    if (not len(view.times) or view.times[0] != window.start_ms or view.closes[-1] != window.end_ms - 1
            or len(view.times) != (window.end_ms - window.start_ms) // BAR_MS):
        raise ValueError("OOS replay window lacks complete 15m clock coverage")
    window.check(view.times)
    window.check(view.closes)
    view.fields = {symbol: tuple(column[left:right] for column in fields) for symbol, fields in tape.fields.items()}
    return view


def regime_indicators(warmup, market, lock):
    """Use the exact Phase 1.6 indicator rules with an isolated 2024-plus-authorized guard."""
    def check(values):
        earlier = values[values < lock.start_ms]
        if len(earlier) and earlier.min() < WARM_START:
            raise ValueError("Regime warm-up precedes 2024")
        guard_timestamps(earlier)
        lock.check(values[values >= lock.start_ms])

    roll = scoped(daily_rollup, guard_timestamps=check)
    detect = scoped(daily_regimes, guard_timestamps=check)
    daily, four_market = {}, {}
    for symbol, data in market.items():
        merged = {name: pd.concat([warmup[symbol][name], data[name]], ignore_index=True)
                  for name in ("15m", "4h", "funding")}
        days = roll(merged["15m"])
        if not days.available.all():
            raise ValueError("R1 requires complete UTC trade days in the warm-up and OOS window")
        daily[symbol] = detect(days)
        four_market[symbol] = merged
    prepare = scoped(prepare_four_hour, guard_timestamps=check)
    return daily, rows_by_close(prepare(four_market, daily))


def routed_replay(window, seeded, policy, labels, config, capital, slippage):
    def check(values):
        first = int(values[0])
        if first not in (window.start_ms - BAR_MS, window.start_ms - 1):
            raise ValueError("The only prior R1 clock tick must be the signal seed")
        window.check(values[1:])

    frozen = scoped(trend_engine.simulate_targets, guard_timestamps=check)
    adapter = scoped(regime_replay.replay, trend_engine=SimpleNamespace(
        Ledger=trend_engine.Ledger, simulate_targets=frozen))
    run, _ = adapter(seeded, policy, config, capital=capital, slippage=slippage,
                     regime_at_open=labels, audited=False, seeded=True)
    return run


class Study:
    def __init__(self, lock, market, warm, config):
        self.lock, self.config = lock, config
        self.futures, self.spot = Tape(market, config), Tape(spot_data(market), config)
        self.trend_daily, self.trend_four = prepare_features(warm, market, lock)
        self.regime_daily, self.regime_four = regime_indicators(warm, market, lock)

    def replay(self, start, end, capital, *, slippage=0.001, benchmarks=True, diagnostic=False):
        window = subwindow(self.lock, start, end)
        perp_alias = slice_tape(self.futures, window)
        spot_alias = slice_tape(self.spot, window)
        seeded_perp = seed_tape(perp_alias, window)
        seeded_spot = seed_tape(spot_alias, window)
        policy = RecordingPolicy(make_policy(T2_LO, self.trend_daily, self.trend_four))
        config = self.config
        perp = simulate(window, seeded_perp, policy, capital, slippage, config.maintenance_margin, seeded=True)
        if any(target.weight is not None and target.weight < 0
               for row in policy.recorded.values() for target in row.values()):
            raise AssertionError("The frozen long-only policy emitted a short directive")
        results = {T2_LO: perp}
        for name, fee in ((SPOT, 0.001), (BNB, 0.00075)):
            results[name] = simulate(window, seeded_spot, FixedDirectives(policy.recorded), capital, slippage,
                                     config.maintenance_margin, seeded=True, spot_fee=fee)
        if benchmarks:
            results[B0_PERP] = passive(perp_alias, (BTC,), replace(config, capital=capital))
            results[B0_SPOT] = spot_proxy(spot_alias, (BTC,), capital)
        if diagnostic:
            labels = {s: open_regime(table, seeded_perp.times) for s, table in self.regime_daily.items()}
            state = RegimePolicy(R1, self.regime_four, seeded_perp.times)
            results[R1] = routed_replay(window, seeded_perp, state, labels, config, capital, slippage)
        return results


def describe(runs):
    result = {}
    for name, run in runs.items():
        assert np.isfinite(run.equity).all()
        metrics = summary(run)
        pnl = float(run.equity[-1] - run.capital)
        if not np.isclose(pnl, metrics["net_pnl_usdt"], atol=1e-7, rtol=1e-10):
            raise AssertionError(f"{name} closed episodes do not reconcile to ending equity")
        result[name] = {
            **metrics, "opening_cash_usdt": run.capital, "ending_equity_usdt": float(run.equity[-1]),
            "lowest_marked_equity_usdt": float(min(run.capital, run.equity.min())),
            "first_fill_utc": (pd.Timestamp(min(row["fill_ms"] for row in run.trades), unit="ms", tz="UTC").isoformat()
                               if run.trades else None),
            "costs": cost_attribution(run.trades), "order_counts": dict(run.counts),
            "long_closed": sum(row["side"] == "long" for row in run.trades),
            "short_closed": sum(row["side"] == "short" for row in run.trades),
        }
    return result


def reconcile_one_shot(full, original):
    exact = ("net_return", "gross_return", "sharpe_365", "mdd", "expectancy_usdt",
             "closed_trades", "long_exposure", "short_exposure", "net_pnl_usdt")
    for name in FULL_VARIANTS:
        for key in exact:
            a, b = full[name][key], original["main"][name][key]
            if a is None or b is None:
                same = a is b
            else:
                same = np.isclose(a, b, rtol=0, atol=1e-10)
            if not same:
                raise AssertionError(f"Frozen full-window replay mismatch: {name} {key}")


def matched_control(original, observed):
    metric = original["random"]
    records = metric["per_seed"]
    if len(records) != 100:
        raise ValueError("The original matched control must have exactly 100 seeds")
    ranking = percentiles([{"net_return": row["net_return"]} for row in records])
    p_numerator = 1 + sum(row["net_return"] >= observed for row in records)
    if (ranking["net_return"] != metric["distribution"]["net_return"]
            or p_numerator != metric["upper_tail_numerator"] or metric["denominator"] != 101):
        raise AssertionError("The verified 100-seed control does not reconcile")
    return metric


def monthly(study):
    records = []
    end = study.lock.end
    for start in pd.date_range(study.lock.start, end, freq="MS", inclusive="left"):
        horizons, partial = {}, None
        for length in HORIZONS:
            stop = start + pd.Timedelta(days=length)
            if stop <= end:
                results = study.replay(start, stop, PILOT_CAPITAL)
                horizons[length] = {name: float(result.equity[-1] / PILOT_CAPITAL - 1)
                                    for name, result in results.items()}
            else:
                horizons[length] = None
                if partial is None:
                    truncated = study.replay(start, end, PILOT_CAPITAL)
                    partial = {name: float(result.equity[-1] / PILOT_CAPITAL - 1)
                               for name, result in truncated.items()}
        records.append({"start_utc": start.date().isoformat(), "complete": horizons, "days_available": (end - start).days,
                        "censored_to_end": partial})
        if start.month == 12:
            print(f"Monthly fresh-cash OOS starts complete through {start.date()}.", flush=True)
    complete = {name: {length: distribution([row["complete"][length][name] for row in records
                                             if row["complete"][length] is not None])
                       for length in HORIZONS} for name in FULL_VARIANTS}
    return {"rows": records, "complete_windows": complete}


def assess(prior_verdict, full, audits):
    def safe(row, pilot):
        minimum = row["min_order_usdt"]
        return (row["liquidations"] == 0 and row["max_gross"] <= 1.0 and row["lowest_marked_equity_usdt"] > 0
                and (not pilot or (minimum is not None and minimum >= 10)))

    result = {}
    for name in FEE_VARIANTS:
        pilot_checks = {case: {bps: safe(cases[bps][PILOT_CAPITAL][name], True) for bps in (10, 20)}
                        for case, cases in audits.items()}
        tail = audits["full"][20][PROTOCOL_CAPITAL][name]
        checks = {
            "original_frozen_strategy_go": prior_verdict == "GO",
            "full_default_positive_net_and_expectancy": (full[name]["net_return"] > 0
                and full[name]["expectancy_usdt"] is not None and full[name]["expectancy_usdt"] > 0),
            "full_20bps_positive_net_and_expectancy": (tail["net_return"] > 0
                and tail["expectancy_usdt"] is not None and tail["expectancy_usdt"] > 0),
            "pilot_10bps_all_starts": all(item[10] for item in pilot_checks.values()),
            "pilot_20bps_all_starts": all(item[20] for item in pilot_checks.values()),
            "standard_capital_safe_under_20bps": all(
                safe(cases[20][PROTOCOL_CAPITAL][name], False) for cases in audits.values()),
        }
        result[name] = {"pass": all(checks.values()), "checks": checks, "pilot_by_case": pilot_checks}
    eligible = [name for name in FEE_VARIANTS if result[name]["pass"]]
    best = max(eligible, key=lambda name: full[name]["net_return"]) if eligible else None
    return {"verdict": "GO" if best else "NO-GO", "recommended": best,
            "net_return_winner": max(FEE_VARIANTS, key=lambda name: full[name]["net_return"]), "variants": result}


def calculate(study, original, provenance, peak):
    lock = study.lock
    starts = {"full": lock.start, "october_peak": pd.Timestamp(peak["first_trade_open_utc"]), "october_01": FIXED_START}
    full_runs = study.replay(lock.start, lock.end, PROTOCOL_CAPITAL)
    full = describe(full_runs)
    reconcile_one_shot(full, original)
    audits = {}
    for name, start in starts.items():
        audits[name] = {}
        for cost in (10, 20):
            audits[name][cost] = {}
            for capital in (PROTOCOL_CAPITAL, PILOT_CAPITAL):
                if name == "full" and cost == 10 and capital == PROTOCOL_CAPITAL:
                    audits[name][cost][capital] = full
                else:
                    runs = study.replay(start, lock.end, capital, slippage=cost / 10_000, benchmarks=cost == 10,
                                        diagnostic=name != "full" and cost == 10)
                    audits[name][cost][capital] = describe(runs)
        print(f"Completed Phase 2b stress window {name} from {start.isoformat()}.", flush=True)
    matched = matched_control(original, full[T2_LO]["net_return"])
    return {
        "window": {"start_utc": lock.start.isoformat(), "end_utc_exclusive": lock.end.isoformat(),
                   "latest_complete_day_utc": (lock.end - pd.Timedelta(days=1)).date().isoformat()},
        "provenance": provenance, "october_peak": peak, "starts": {name: utc.isoformat() for name, utc in starts.items()},
        "full": full, "random": matched, "audits": audits,
        "rolling": {name: rolling_windows(run, HORIZONS) for name, run in full_runs.items()},
        "monthly": monthly(study), "decision": assess(original["verdict"], full, audits),
    }


def main(argv=None):
    from .oos_stress_report import render

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-sealed-oos", action="store_true")
    args = parser.parse_args(argv)
    lock = authorize(args.allow_sealed_oos)
    latest_end = min(pd.Timestamp.now(tz="UTC").normalize(), pd.Timestamp("2027-01-01T00:00:00Z"))
    market, original, provenance = verified_snapshot(lock, latest_end)
    print(f"Reverified {provenance['raw_payloads_verified']} raw payloads through "
          f"{(lock.end - pd.Timedelta(days=1)).date()}.", flush=True)
    study = Study(lock, market, load_warmup(), load_settings())
    findings = calculate(study, original, provenance, peak_close(market[BTC]["15m"]))
    markdown = render(findings)
    atomic_bytes(ARTIFACTS / "oos_peak_and_arbitrary_report.json", encode(findings))
    atomic_bytes(ARTIFACTS / "oos_peak_and_arbitrary_report.md", (markdown + "\n").encode("utf-8-sig"))
    print(f"Phase 2b complete. {findings['decision']['verdict']}, "
          f"execution {findings['decision']['recommended']}.", flush=True)


if __name__ == "__main__":
    main()
