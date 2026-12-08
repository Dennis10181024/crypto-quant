from copy import deepcopy
import json
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from crypto_quant import oos_stress
from crypto_quant.config import BAR_MS, SealedDataError, load_settings
from crypto_quant.oos_data import rollup
from crypto_quant.oos_protocol import Registration, digest
from crypto_quant.phase16_analysis import rolling_windows
from crypto_quant.strategies.regime_adaptive import R1
from crypto_quant.strategies.trend_strategies import T2_LO

from test_oos_protocol import lock_for, market_fixture

START = pd.Timestamp("2025-01-01T00:00:00Z")
END = pd.Timestamp("2026-12-08T00:00:00Z")


def test_stress_cli_requires_oos_authorization_before_snapshot_access(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("The unopted-in stress runner touched the OOS snapshot")

    monkeypatch.setattr(oos_stress, "verified_snapshot", unexpected)
    with pytest.raises(SealedDataError, match="--allow-sealed-oos"):
        oos_stress.main([])


def test_latest_complete_day_must_match_verified_snapshot(monkeypatch):
    lock = Registration("fixture", START, END, "fixture")

    def unexpected(*args, **kwargs):
        pytest.fail("The stale snapshot was read as though its window were complete")

    monkeypatch.setattr(oos_stress, "load_verified", unexpected)
    with pytest.raises(ValueError, match="requested cutoff"):
        oos_stress.verified_snapshot(lock, END + pd.Timedelta(days=1))


def test_snapshot_checks_hash_of_original_report_before_reuse(tmp_path, monkeypatch):
    lock = Registration("fixture", START, END, "fixture")
    inputs = "verified"
    monkeypatch.setattr(oos_stress, "load_verified", lambda *args, **kwargs: ({}, inputs))
    outputs = {
        "final_oos_metrics.json": b"{}",
        "final_oos_report.md": b"original",
        "t2_lo_oos_trades.csv": b"id",
    }
    receipt = {"status": "completed", "protocol_sha256": lock.sha256, "phase15_commit": lock.commit,
               "inputs_sha256": inputs, "outputs": {name: digest(payload) for name, payload in outputs.items()}}
    (tmp_path / "one_shot_receipt.json").write_text(json.dumps(receipt), encoding="utf-8")
    for name, payload in outputs.items():
        (tmp_path / name).write_bytes(payload)
    (tmp_path / "final_oos_report.md").write_bytes(b"modified")
    with pytest.raises(ValueError, match="Original one-shot output hash mismatch: final_oos_report.md"):
        oos_stress.verified_snapshot(lock, END, artifacts=tmp_path, processed=tmp_path, raw=tmp_path)


def test_highest_october_close_uses_earliest_tie_and_first_open_after_it():
    month = oos_stress.FIXED_START.value // 1_000_000
    after = oos_stress.OCTOBER_END.value // 1_000_000
    times = np.arange(month - BAR_MS, after + BAR_MS, BAR_MS) + BAR_MS - 1
    values = np.full(len(times), 100.0)
    values[[0, -1]] = 1000
    values[[55, 96]] = 500
    frame = pd.DataFrame({"close_ms": times, "close": values, "high": values + 9000}, index=np.zeros(len(times)))
    peak = oos_stress.peak_close(frame)
    chosen = pd.Timestamp(times[55], unit="ms", tz="UTC")
    assert peak["close_utc"] == chosen.isoformat()
    assert peak["first_trade_open_utc"] == (chosen + pd.Timedelta(milliseconds=1)).isoformat()
    assert peak["price"] == 500 and peak["ties"] == 2


@pytest.mark.parametrize(("start", "end", "message"), [
    (START - pd.Timedelta(minutes=15), END, "authorized OOS"),
    (START, END + pd.Timedelta(minutes=15), "authorized OOS"),
    (START + pd.Timedelta(minutes=1), END, "15m opening grid"),
])
def test_invalid_cold_window_is_rejected(start, end, message):
    with pytest.raises(ValueError, match=message):
        oos_stress.subwindow(Registration("fixture", START, END, "fixture"), start, end)


def test_cold_replay_has_fresh_cash_warm_signals_and_scoped_r1_diagnostic():
    lock = lock_for(days=23)
    warm, market = market_fixture(lock)
    config = load_settings()
    study = oos_stress.Study(lock, market, warm, config)
    cold_start = lock.start + pd.Timedelta(days=16)
    result = study.replay(cold_start, lock.end, 300, diagnostic=True)
    warm_run = study.replay(lock.start, lock.end, 300, benchmarks=False)[T2_LO]
    cold = result[T2_LO]
    r1 = result[R1]
    first = cold_start.value // 1_000_000
    for run in (cold, r1):
        assert run.capital == 300 and run.times[0] == first
        assert run.trades and min(row["fill_ms"] for row in run.trades) == first
        assert all(row["exit_ms"] >= first for row in run.trades)
        assert run.equity[0] < 300
        assert run.equity[-1] == pytest.approx(300 + sum(row["net_pnl_usdt"] for row in run.trades))
    assert warm_run.equity[np.searchsorted(warm_run.times, first)] > cold.equity[0]
    for name in (oos_stress.SPOT, oos_stress.BNB):
        assert all(row["funding_pnl"] == 0 for row in result[name].trades)
        assert min(row["fill_ms"] for row in result[name].trades) == first
    assert sum(row["taker_fees"] for row in result[oos_stress.SPOT].trades) > sum(
        row["taker_fees"] for row in result[oos_stress.BNB].trades)


def test_future_oos_mutation_leaves_cold_start_equities_up_to_cutoff_unchanged():
    lock = lock_for(days=22)
    warm, market = market_fixture(lock)
    changed = deepcopy(market)
    start = lock.start + pd.Timedelta(days=12, minutes=15)
    cut_ms = (start + pd.Timedelta(days=3)).value // 1_000_000 - 1
    for symbol, group in changed.items():
        for kind in ("15m", "spot_15m"):
            bars = group[kind]
            future = bars.close_ms > cut_ms
            prices = ["open", "high", "low", "close", "mark_open", "mark_high", "mark_low", "mark_close"]
            bars.loc[future, prices] *= np.linspace(1.3, 2.2, int(future.sum()))[:, None]
        group["4h"] = rollup(group["15m"], "4h")
        group["funding"].loc[group["funding"].source_ms > cut_ms, "funding_rate"] = 0.006
    config = load_settings()
    a = oos_stress.Study(lock, market, warm, config).replay(start, lock.end, 300, diagnostic=True)
    b = oos_stress.Study(lock, changed, warm, config).replay(start, lock.end, 300, diagnostic=True)
    for name in (*oos_stress.FEE_VARIANTS, R1):
        prior = a[name].times < cut_ms
        assert any(row["fill_ms"] <= cut_ms for row in a[name].trades)
        for field in ("equity", "long_weight", "short_weight"):
            np.testing.assert_array_equal(getattr(a[name], field)[prior], getattr(b[name], field)[prior])


def test_all_monthly_starts_remain_separate_from_incomplete_horizons():
    lock = Registration("fixture", START, END, "fixture")
    calls = []

    def replay(start, end, capital):
        assert capital == 300 and lock.start <= start < end <= lock.end
        calls.append((start, end))
        return {name: SimpleNamespace(equity=[300 + (end - start).days]) for name in oos_stress.FULL_VARIANTS}

    results = oos_stress.monthly(SimpleNamespace(lock=lock, replay=replay))
    assert len(results["rows"]) == 24
    for name in oos_stress.FULL_VARIANTS:
        assert results["complete_windows"][name][90]["windows"] == 21
        assert results["complete_windows"][name][180]["windows"] == 18
    final = results["rows"][-1]
    assert final["start_utc"] == "2026-12-01" and final["days_available"] == 7
    assert final["complete"] == {90: None, 180: None}
    assert final["censored_to_end"][T2_LO] == pytest.approx(7 / 300)
    assert sum(1 for start, _ in calls if start.date().isoformat() == final["start_utc"]) == 1


def test_rolling_windows_count_every_eligible_utc_day():
    n = 200
    start = START.value // 1_000_000
    times = start + np.arange(n) * 86_400_000
    run = SimpleNamespace(times=times, capital=1, equity=1.001 ** np.arange(1, n + 1))
    result = rolling_windows(run, oos_stress.HORIZONS)
    assert result[90]["windows"] == 111 and result[180]["windows"] == 21
    assert result[180]["worst"] == pytest.approx(1.001**180 - 1)


def test_demo_gate_rejects_unsafe_or_negative_stressed_execution():
    normal = {"net_return": 0.15, "expectancy_usdt": 1.0, "liquidations": 0,
              "max_gross": 1.0, "min_order_usdt": 10.0, "lowest_marked_equity_usdt": 100}
    full = {name: normal.copy() for name in oos_stress.FEE_VARIANTS}
    audits = {case: {bps: {capital: {name: normal.copy() for name in oos_stress.FEE_VARIANTS}
                            for capital in (300, 1000)} for bps in (10, 20)}
              for case in ("full", "october_peak", "october_01")}
    audits["october_peak"][20][300][T2_LO]["min_order_usdt"] = 9.99
    audits["full"][20][1000][oos_stress.BNB]["net_return"] = -0.01
    verdict = oos_stress.assess("GO", full, audits)
    assert verdict["verdict"] == "GO" and verdict["recommended"] == oos_stress.SPOT
    assert not verdict["variants"][T2_LO]["checks"]["pilot_20bps_all_starts"]
    assert not verdict["variants"][oos_stress.BNB]["checks"]["full_20bps_positive_net_and_expectancy"]
    assert oos_stress.assess("NO-GO", full, audits)["verdict"] == "NO-GO"
