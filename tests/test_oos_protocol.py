from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from crypto_quant import oos_eval
from crypto_quant.config import BAR_MS, FUND_MS, ROOT, SealedDataError, load_settings
from crypto_quant.data_quality import load_frame
from crypto_quant.engine import Tape
from crypto_quant.oos_data import read_rows, rollup
from crypto_quant.oos_protocol import FROZEN_FILES, Registration, authorize
from crypto_quant.oos_replay import (FixedDirectives, RecordingPolicy, make_policy, prepare_features,
                                     seed_tape, simulate, spot_data)
from crypto_quant.strategies.trend_strategies import T2_LO

BEGIN = pd.Timestamp("2025-01-01T00:00:00Z")


def lock_for(days=12):
    return Registration("fixture", BEGIN, BEGIN + pd.Timedelta(days=days), "fixture")


def test_dev_loader_and_default_oos_runner_are_sealed(monkeypatch):
    def unexpected(*args):
        pytest.fail("The unopted-in runner tried to execute the replay")

    monkeypatch.setattr(oos_eval, "evaluate", unexpected)
    with pytest.raises(SealedDataError, match="--allow-sealed-oos"):
        oos_eval.main([])
    with pytest.raises(SealedDataError):
        load_frame(Path("must-not-be-opened"), end="2025-01-01T00:00:00Z")


def test_modified_code_rejected_before_oos_input_load(tmp_path, monkeypatch):
    for name in FROZEN_FILES:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / name).read_bytes())
    altered = tmp_path / "src/crypto_quant/trend_engine.py"
    altered.write_bytes(altered.read_bytes() + b"\n# mismatched")
    monkeypatch.setattr(oos_eval, "authorize", lambda allowed: authorize(allowed, root=tmp_path))

    def unexpected(*args):
        pytest.fail("A hash mismatch reached the OOS evaluator")

    monkeypatch.setattr(oos_eval, "evaluate", unexpected)
    with pytest.raises(SealedDataError, match="hash mismatch"):
        oos_eval.main(["--allow-sealed-oos"])


def test_one_shot_receipt_is_exclusive(tmp_path):
    lock = lock_for()
    path = tmp_path / "attempt.json"
    first = oos_eval.begin_attempt(path, lock, "test-sha")
    content = path.read_bytes()
    assert first["status"] == "started"
    with pytest.raises(ValueError, match="already recorded"):
        oos_eval.begin_attempt(path, lock, "other-sha")
    assert content == path.read_bytes()


def test_spot_microsecond_klines_remain_inside_locked_millisecond_grid():
    lock = lock_for()
    opener = lock.start_ms * 1000
    closer = opener + BAR_MS * 1000 - 1
    rows = [[opener, 100, 104, 98, 101, 2, closer]]
    frame = read_rows(rows, "spot", lock)
    assert frame.open_ms.iloc[0] == lock.start_ms
    assert frame.close_ms.iloc[0] == lock.start_ms + BAR_MS - 1
    with pytest.raises(SealedDataError):
        read_rows([[lock.end_ms * 1000, 100, 104, 98, 101, 2, lock.end_ms * 1000 + 10]], "spot", lock)


def market_fixture(lock):
    warm_start = lock.start_ms - 90 * 96 * BAR_MS
    times = np.arange(warm_start, lock.end_ms, BAR_MS, dtype=np.int64)
    index = np.arange(len(times))
    price = 100 * np.exp(0.00015 * index + 0.0004 * np.sin(index / 11))
    bars = pd.DataFrame({"open_ms": times, "close_ms": times + BAR_MS - 1, "open": price,
                         "high": price * 1.0014, "low": price * 0.9986, "close": price * 1.0001,
                         "volume": 150.0, "available": True})
    for key in ("open", "high", "low", "close"):
        bars[f"mark_{key}"] = bars[key]
    dates = np.arange(warm_start, lock.end_ms, FUND_MS, dtype=np.int64)
    funding = pd.DataFrame({"settlement_ms": dates, "source_ms": dates + 2, "funding_rate": 0.0001})
    warm = bars[bars.open_ms < lock.start_ms].reset_index(drop=True)
    oos = bars[bars.open_ms >= lock.start_ms].reset_index(drop=True)
    symbol = "BTCUSDT"
    return ({symbol: {"15m": warm, "4h": rollup(warm, "4h"),
                      "funding": funding[funding.settlement_ms < lock.start_ms]}},
            {symbol: {"15m": oos, "4h": rollup(oos, "4h"), "spot_15m": oos.copy(),
                      "funding": funding[funding.settlement_ms >= lock.start_ms]}})


def test_warmup_boundary_starts_flat_and_future_mutation_leaves_outputs_exact():
    lock = lock_for()
    warm, market = market_fixture(lock)
    changed = {symbol: {key: value.copy() for key, value in inputs.items()} for symbol, inputs in market.items()}
    before = lock.start_ms + 4 * 96 * BAR_MS + 5 * BAR_MS - 1
    fields = ["open", "high", "low", "close", "volume", "mark_open", "mark_high", "mark_low", "mark_close"]
    for data in changed.values():
        future = data["15m"].close_ms > before
        data["15m"].loc[future, fields] *= np.linspace(1.7, 3.5, future.sum())[:, None]
        data["funding"].loc[data["funding"].source_ms > before, "funding_rate"] = -0.005
        data["4h"] = rollup(data["15m"], "4h")
    ad, af = prepare_features(warm, market, lock)
    bd, bf = prepare_features(warm, changed, lock)
    for a, b in ((ad["BTCUSDT"], bd["BTCUSDT"]), (af["BTCUSDT"], bf["BTCUSDT"])):
        pd.testing.assert_frame_equal(a[a.close_ms <= before], b[b.close_ms <= before], check_exact=True)
    assert np.isfinite(af["BTCUSDT"].iloc[0][["score", "atr", "vol", "funding"]]).all()
    cfg = load_settings()
    first = RecordingPolicy(make_policy(T2_LO, ad, af))
    second = RecordingPolicy(make_policy(T2_LO, bd, bf))
    both = [
        simulate(lock, seed_tape(Tape(data, cfg), lock), policy, 1000, 0.001, 0.005, seeded=True)
        for data, policy in ((market, first), (changed, second))
    ]
    assert both[0].times[0] == lock.start_ms
    assert both[0].capital == 1000 and both[0].trades[0]["fill_ms"] == lock.start_ms
    assert all(row["fill_ms"] >= lock.start_ms for row in both[0].trades)
    left, right = ({t: orders for t, orders in policy.recorded.items() if t <= before}
                   for policy in (first, second))
    assert left and left == right
    prefix = both[0].times <= before
    for attribute in ("equity", "gross_equity", "long_weight", "short_weight"):
        np.testing.assert_array_equal(getattr(both[0], attribute)[prefix], getattr(both[1], attribute)[prefix])


def test_real_spot_adapter_uses_identical_directives_and_zero_funding():
    lock = lock_for()
    warm, market = market_fixture(lock)
    cfg = load_settings()
    daily, four = prepare_features(warm, market, lock)
    policy = RecordingPolicy(make_policy(T2_LO, daily, four))
    perp = simulate(lock, seed_tape(Tape(market, cfg), lock), policy, 1000, 0.001, 0.005, seeded=True)
    spot = seed_tape(Tape(spot_data(market), cfg), lock)
    standard = simulate(lock, spot, FixedDirectives(policy.recorded), 1000, 0.001, 0.005,
                        seeded=True, spot_fee=0.001)
    discounted = simulate(lock, spot, FixedDirectives(policy.recorded), 1000, 0.001, 0.005,
                          seeded=True, spot_fee=0.00075)
    assert len(standard.trades) > 0 and standard.trades[0]["fill_ms"] == perp.trades[0]["fill_ms"]
    assert sum(t["funding_pnl"] for t in perp.trades) < 0
    assert all(t["funding_pnl"] == 0 for t in standard.trades)
    assert sum(t["taker_fees"] for t in discounted.trades) < sum(t["taker_fees"] for t in standard.trades)
