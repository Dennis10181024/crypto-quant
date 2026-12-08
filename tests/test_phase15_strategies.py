from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from crypto_quant.config import BAR_MS, FUND_MS, START, SealedDataError, load_settings
from crypto_quant.data_quality import resample
from crypto_quant.engine import Tape
from crypto_quant.phase15 import main
from crypto_quant.strategies.snr_1h_confirm import SNRPolicy, hourly_setups
from crypto_quant.strategies.trend_strategies import (
    T1_LS, T2_LS, Target, TrendPolicy, daily_features, daily_rollup, daily_target, four_hour_features,
    four_hour_target, funding_72h, throttle,
)
from crypto_quant.trend_engine import simulate_targets

ORIGIN = START.value // 1_000_000


def _series(ohlc, initial_ms=ORIGIN, marks=None, funding=None):
    grid = initial_ms + np.arange(len(ohlc)) * BAR_MS
    bars = pd.DataFrame(ohlc, columns=["open", "high", "low", "close"], dtype=float)
    mark_source = np.asarray(ohlc if marks is None else marks)
    for i, name in enumerate(("open", "high", "low", "close")):
        bars[f"mark_{name}"] = mark_source[:, i]
    bars = bars.assign(open_ms=grid, close_ms=grid + BAR_MS - 1, volume=100.0, available=True)
    rates = pd.DataFrame({"settlement_ms": pd.Series(dtype="int64"), "funding_rate": pd.Series(dtype=float),
                          "source_ms": pd.Series(dtype="int64")}) if funding is None else funding
    return {"15m": bars, "funding": rates}


def _market():
    rng = np.random.default_rng(300)
    n = 28_800
    opening = 100 * np.exp(np.r_[0.0, np.cumsum(rng.normal(0.000045, 0.006, n-1))])
    close = opening * np.exp(rng.normal(0.0, 0.005, n))
    high = np.maximum(opening, close) * (1 + rng.uniform(0.001, 0.008, n))
    low = np.minimum(opening, close) * (1 - rng.uniform(0.001, 0.008, n))
    settlements = np.arange(ORIGIN, ORIGIN + n * BAR_MS, FUND_MS, dtype="int64")
    funding = pd.DataFrame({"settlement_ms": settlements, "source_ms": settlements + 2,
                            "funding_rate": rng.normal(0.00002, 0.00015, len(settlements))})
    data = _series(np.column_stack([opening, high, low, close]), funding=funding)
    data["15m"]["volume"] = rng.lognormal(7, 0.3, n)
    for interval in ("1h", "4h"):
        data[interval] = resample(data["15m"], interval)
    return data


def _prepared(data, name):
    if name == T1_LS:
        return daily_features(daily_rollup(data["15m"]), data["funding"])
    if name == T2_LS:
        return four_hour_features(data["4h"], data["funding"])
    return hourly_setups(data)


@pytest.mark.parametrize("name", [T1_LS, T2_LS, "SNR"])
def test_full_future_mutation_leaves_prior_signals_and_simulated_weights_exact(name):
    config = load_settings()
    original = _market()
    changed = {key: frame.copy() for key, frame in original.items()}
    i = 21_462
    cutoff = int(original["15m"].close_ms.iloc[i])
    future = changed["15m"].close_ms > cutoff
    fields = ["open", "high", "low", "close", "mark_open", "mark_high", "mark_low", "mark_close", "volume"]
    changed["15m"].loc[future, fields] *= np.linspace(2.0, 8.0, future.sum())[:, None]
    for interval in ("1h", "4h"):
        changed[interval] = resample(changed["15m"], interval)
    changed["funding"].loc[changed["funding"].source_ms > cutoff, "funding_rate"] = 0.01
    a, b = _prepared(original, name), _prepared(changed, name)
    if name == "SNR":
        commands = [{t: order for t, order in result[0].items() if t <= cutoff} for result in (a, b)]
        assert commands[0] and commands[0] == commands[1]
        left, right = SNRPolicy({"BTCUSDT": a}), SNRPolicy({"BTCUSDT": b})
    else:
        pd.testing.assert_frame_equal(a[a.close_ms <= cutoff], b[b.close_ms <= cutoff], check_exact=True)
        left, right = TrendPolicy(name, {"BTCUSDT": a}), TrendPolicy(name, {"BTCUSDT": b})
    anchor = simulate_targets(Tape({"BTCUSDT": original}, config), left)
    mutated = simulate_targets(Tape({"BTCUSDT": changed}, config), right)
    assert any(row["fill_ms"] <= cutoff for row in anchor.trades)
    for attr in ("long_weight", "short_weight", "equity", "gross_equity"):
        np.testing.assert_array_equal(getattr(anchor, attr)[:i + 1], getattr(mutated, attr)[:i + 1])


def test_full_utc_day_requires_every_constituent_trade_candle():
    bars = _market()["15m"].iloc[:192]
    incomplete = bars.drop(index=5)
    daily = daily_rollup(incomplete)
    assert daily["available"].tolist() == [False, True]
    assert pd.isna(daily.high.iloc[0])
    expected = bars.iloc[96:192]
    assert daily.close_ms.iloc[1] == expected.close_ms.iloc[-1]
    assert daily.high.iloc[1] == expected.high.max()


def test_daily_and_4h_throttles_and_funding_source_delay():
    assert throttle(0.5, 0.60, 0, daily=True) == 0.5
    assert throttle(0.5, 0.61, 0, daily=True) == 0.0
    assert throttle(0.5, 0.79, 1, daily=True) == 0.5
    assert throttle(0.5, 0.81, 1, daily=True) == 0.25
    assert throttle(-0.35, -0.41, 0, daily=True) == 0.0
    assert throttle(-0.35, -0.61, -1, daily=True) == -0.175
    assert throttle(0.5, 0.61, 0, daily=False) == 0.25
    assert throttle(-0.35, -0.41, 0, daily=False) == -0.175
    times = ORIGIN + np.arange(11) * FUND_MS
    frame = pd.DataFrame({"settlement_ms": times, "source_ms": times + 2, "funding_rate": np.repeat(0.0008, 11)})
    cut = times[9] - 1
    baseline = funding_72h(frame, np.array([cut, times[9] + 1, times[9] + 2]))
    amended = frame.copy()
    amended.loc[amended.source_ms > cut, "funding_rate"] = 0.002
    np.testing.assert_array_equal(funding_72h(amended, np.array([cut])), baseline[:1])
    assert baseline[0] == pytest.approx(0.876)
    assert np.isnan(baseline[1])
    assert baseline[2] == pytest.approx(0.876)


def test_missing_funding_never_blocks_a_technically_due_exit():
    daily = SimpleNamespace(close=90, atr=3, ema60=95, vol=0.5, lo10=92, funding=np.nan)
    four_hour = SimpleNamespace(close=90, atr=3, score=0.05, vol=0.5, funding=np.nan)
    assert daily_target(daily, held=1, short=True).weight == 0.0
    order, _ = four_hour_target(four_hour, cooldown=0, short=True)
    assert order.weight == 0.0


class Planned:
    def __init__(self, orders):
        self.orders = orders
        self.event_times = set(orders)

    def targets(self, close_ms, positions):
        return self.orders[close_ms]

    def stopped(self, symbol, direction):
        pass


def test_deadband_prevents_churn_but_zero_target_flattens_next_open():
    tape = Tape({"BTCUSDT": _series([(100, 100.1, 99.9, 100)] * 6)}, load_settings())
    policy = Planned({
        tape.closes[0]: {"BTCUSDT": Target(weight=0.5)},
        tape.closes[1]: {"BTCUSDT": Target(weight=0.54)},
        tape.closes[2]: {"BTCUSDT": Target(weight=0.0)},
    })
    run = simulate_targets(tape, policy)
    assert run.counts["execution_orders"] == 2 and run.counts["deadband_skips"] == 1
    assert run.trades[0]["fill_ms"] == tape.times[1]
    assert run.trades[0]["exit_ms"] == tape.times[3]
    assert run.trades[0]["exit_reason"] == "signal_exit"


def test_hourly_rejection_stop_has_priority_over_tp1_in_entry_bar():
    prices = [(100, 101, 99, 100), (100, 110, 97, 103), (103, 104, 102, 103)]
    tape = Tape({"BTCUSDT": _series(prices)}, load_settings())
    policy = Planned({tape.closes[0]: {"BTCUSDT": Target(weight=1, structural_stop=98, risk_atr=1)}})
    run = simulate_targets(tape, policy)
    assert run.trades[0]["fill_ms"] == run.trades[0]["exit_ms"] == tape.times[1]
    assert run.trades[0]["exit_reason"] == "stop"
    assert run.counts["tp1"] == 0 and run.trades[0]["net_pnl_usdt"] < 0


def test_catastrophe_stop_requires_a_closed_score_reset_before_reentry():
    prices = [(100, 100.1, 99.9, 100), (100, 100.1, 97, 100), *[(100, 100.5, 99.5, 100)] * 4]
    tape = Tape({"BTCUSDT": _series(prices)}, load_settings())
    features = pd.DataFrame({"close_ms": tape.closes[:4], "close": 100.0, "atr": 0.5, "vol": 0.5,
                             "score": [0.8, 0.8, 0.1, 0.8], "funding": 0.0})
    run = simulate_targets(tape, TrendPolicy(T2_LS, {"BTCUSDT": features}))
    assert [row["open_idx"] for row in run.trades] == [1, 4]
    assert run.trades[0]["exit_reason"] == "stop"
    row = SimpleNamespace(close=100, atr=0.5, vol=0.5, score=-0.8, funding=0)
    flip, cooldown = four_hour_target(row, 1, short=True)
    assert cooldown == 0 and flip.weight < 0


def test_pilot_order_floor_and_combined_gross_leverage():
    data = {s: _series([(100, 100.1, 99.9, 100)] * 6) for s in ("BTCUSDT", "ETHUSDT")}
    tape = Tape(data, load_settings())
    policy = Planned({
        tape.closes[0]: {"BTCUSDT": Target(weight=0.02, rebalance_band=0)},
        tape.closes[1]: {s: Target(weight=0.70) for s in data},
        tape.closes[3]: {s: Target(weight=0.0) for s in data},
    })
    run = simulate_targets(tape, policy, capital=300)
    assert run.counts["min_notional_skips"] == 1
    assert run.min_order_notional >= 10.0
    assert 0.95 < run.max_close_leverage <= 1.0
    assert run.counts["liquidation"] == 0


@pytest.mark.parametrize("side", [1, -1])
def test_target_ledger_applies_exact_settlement_before_next_open_order(side):
    start = ORIGIN + FUND_MS - 2 * BAR_MS
    shape = [(100, 100.1, 99.9, 100)] * 5
    time = ORIGIN + FUND_MS
    rates = pd.DataFrame({"settlement_ms": [time], "source_ms": [time + 2], "funding_rate": [0.002]})
    tape = Tape({"BTCUSDT": _series(shape, initial_ms=start, funding=rates)}, load_settings())
    plan = Planned({tape.closes[0]: {"BTCUSDT": Target(weight=side * 0.3)},
                    tape.closes[1]: {"BTCUSDT": Target(weight=0.0)}})
    trade, = simulate_targets(tape, plan).trades
    assert trade["exit_ms"] == time
    assert trade["funding_pnl"] == pytest.approx(-side * 300 * 0.002)


def test_margin_uses_mark_open_to_liquidate_a_short():
    prices = [(100, 100.1, 99.9, 100)] * 4
    marks = [prices[0], prices[1], (210, 211, 209, 210), prices[3]]
    tape = Tape({"BTCUSDT": _series(prices, marks=marks)}, load_settings())
    run = simulate_targets(tape, Planned({tape.closes[0]: {"BTCUSDT": Target(weight=-0.5)}}))
    assert run.counts["liquidation"] == 1
    assert run.trades[0]["exit_ms"] == tape.times[2]


def test_missing_mark_blocks_entry_and_a_due_flatten_waits_for_next_open():
    data = _series([(100, 100.1, 99.9, 100)] * 7)
    bars = data["15m"]
    bars.loc[[1, 4], ["mark_open", "mark_high", "mark_low", "mark_close"]] = np.nan
    bars.loc[[1, 4], "available"] = False
    tape = Tape({"BTCUSDT": data}, load_settings())
    plan = Planned({tape.closes[0]: {"BTCUSDT": Target(weight=0.5)},
                    tape.closes[1]: {"BTCUSDT": Target(weight=0.5)},
                    tape.closes[3]: {"BTCUSDT": Target(weight=0.0)}})
    run = simulate_targets(tape, plan)
    trade, = run.trades
    assert run.counts["blocked_gap"] == 2
    assert trade["fill_ms"] == tape.times[2]
    assert trade["exit_ms"] == tape.times[5]


def test_phase15_cli_and_daily_rollup_enforce_seal():
    with pytest.raises(SealedDataError):
        main(["--end", "2025-01-01T08:00:00+08:00"])
    sealed = int(pd.Timestamp("2025-01-01T00:00:00Z").value // 1_000_000)
    with pytest.raises(SealedDataError):
        daily_rollup(_series([(100, 101, 99, 100)], initial_ms=sealed)["15m"])
