from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from crypto_quant.config import BAR_MS, FUND_MS, DEV_START_UTC, SealedDataError, load_settings
from crypto_quant.data_quality import resample
from crypto_quant.engine import Tape
from crypto_quant.phase16 import Study, date, main
from crypto_quant.regime_detector import Regime, classify, open_regime, prepare_daily, rsi14, true_range
from crypto_quant.regime_replay import replay
from crypto_quant.strategies.regime_adaptive import R1, R2, R3, VARIANTS, RegimePolicy, prepare_four_hour, rows_by_close

SYMBOL = "BTCUSDT"
ORIGIN = pd.Timestamp(DEV_START_UTC).value // 1_000_000


def arrays(start, prices):
    n = len(prices)
    grid = start + np.arange(n) * BAR_MS
    bars = pd.DataFrame({"open_ms": grid, "close_ms": grid + BAR_MS - 1,
                         "open": prices, "high": prices * 1.001,
                         "low": prices * 0.999, "close": prices * 1.0002,
                         "available": True, "volume": np.repeat(100.0, n)})
    for key in ("open", "high", "low", "close"):
        bars[f"mark_{key}"] = bars[key]
    schedule = np.arange(start, grid[-1] + 1, FUND_MS)
    funding = pd.DataFrame({"settlement_ms": schedule, "source_ms": schedule + 2, "funding_rate": 0.0001})
    return {"15m": bars, "4h": resample(bars, "4h"), "funding": funding}


def trend_input(origin=ORIGIN):
    prices = 100 * np.exp(np.arange(160 * 96) * 0.00029)
    return {SYMBOL: arrays(origin, prices)}


def test_wilder_seeds_and_dreiss_formula_on_closed_days():
    data = trend_input()
    periods = prepare_daily(data)[SYMBOL]
    assert periods.atr.first_valid_index() == 13
    assert periods.adx.first_valid_index() == 27
    assert periods.adx.iloc[27] == pytest.approx(100)
    assert periods.ema50.first_valid_index() == 49
    assert periods.ema100.first_valid_index() == 99
    assert rsi14(periods.close).iloc[14] == pytest.approx(100)
    from crypto_quant.strategies.trend_strategies import daily_rollup
    bars = daily_rollup(data[SYMBOL]["15m"])
    block = bars.iloc[:14]
    expected = 100 * np.log10(true_range(block).sum() / (block.high.max() - block.low.min())) / np.log10(14)
    assert periods.chop.iloc[13] == pytest.approx(expected)
    assert periods.chop.dropna().between(0, 100).all()


def test_two_closed_days_hysteresis_and_next_open_application():
    daily = pd.DataFrame({
        "close": [110, 110, 95, 95, 90, 90, 90, 102, 103, 105, 105],
        "ema50": [105, 105, 105, 105, 90, 90, 90, 90, 90, 104, 104],
        "ema100": 100.0, "adx": [24, 24, 20, 20, 24, 24, 16, 20, 20, 24, 24],
        "chop": [45, 45, 45, 45, 45, 45, 60, 55, 55, 45, 45]})
    labels = classify(daily)
    expected = [Regime.SIDEWAYS, Regime.BULL, Regime.BULL, Regime.SIDEWAYS,
                Regime.SIDEWAYS, Regime.BEAR, Regime.SIDEWAYS, Regime.SIDEWAYS,
                Regime.SIDEWAYS, Regime.SIDEWAYS, Regime.BULL]
    assert labels.tolist() == expected
    daily["regime"] = labels
    daily["close_ms"] = ORIGIN + (np.arange(len(daily)) + 1) * 96 * BAR_MS - 1
    transition = daily.close_ms.iloc[1]
    assert open_regime(daily, np.array([transition, transition + 1])).tolist() == [Regime.SIDEWAYS, Regime.BULL]


class Capture(RegimePolicy):
    def __init__(self, *args):
        super().__init__(*args)
        self.intents = {}

    def targets(self, close_ms, positions):
        result = super().targets(close_ms, positions)
        self.intents[close_ms] = result
        return result


@pytest.mark.parametrize("name", VARIANTS)
def test_future_mutation_changes_no_past_labels_order_intents_or_equity(name):
    before = trend_input()
    future = {SYMBOL: {key: table.copy() for key, table in before[SYMBOL].items()}}
    cutoff = ORIGIN + (130 * 96 + 33) * BAR_MS - 1
    bars = future[SYMBOL]["15m"]
    later = bars.close_ms > cutoff
    keys = ["open", "high", "low", "close", "volume", "mark_open", "mark_high", "mark_low", "mark_close"]
    bars.loc[later, keys] *= np.linspace(0.6, 1.3, later.sum())[:, None]
    future[SYMBOL]["4h"] = resample(bars, "4h")
    funding = future[SYMBOL]["funding"]
    funding.loc[funding.source_ms > cutoff, "funding_rate"] = 0.03
    cfg = load_settings()
    tapes, daily, four, policies, results = [], [], [], [], []
    for market in (before, future):
        tape = Tape(market, cfg)
        state = prepare_daily(market)
        features = prepare_four_hour(market, state)
        policy = Capture(name, rows_by_close(features), tape.times)
        labels = {SYMBOL: open_regime(state[SYMBOL], tape.times)}
        run, _ = replay(tape, policy, cfg, regime_at_open=labels)
        tapes.append(tape)
        daily.append(state[SYMBOL])
        four.append(features[SYMBOL])
        policies.append(policy)
        results.append(run)
    for pair in (daily, four):
        pd.testing.assert_frame_equal(pair[0].loc[pair[0].close_ms <= cutoff],
                                      pair[1].loc[pair[1].close_ms <= cutoff], check_exact=True)
    intents = [{ms: targets for ms, targets in policy.intents.items() if ms <= cutoff} for policy in policies]
    assert any(t.weight and t.weight > 0 for orders in intents[0].values() for t in orders.values())
    assert intents[0] == intents[1]
    observed = tapes[0].closes <= cutoff
    for name in ("equity", "gross_equity", "long_weight", "short_weight"):
        np.testing.assert_array_equal(getattr(results[0], name)[observed], getattr(results[1], name)[observed])


def row(regime=Regime.SIDEWAYS, score=0, z=-3.0, rsi=20.0, adx=17.0):
    return SimpleNamespace(regime=regime, score=score, z=z, rsi=rsi, adx=adx,
                           atr=2.0, vol=0.6, range_safe=regime == Regime.SIDEWAYS and adx < 22,
                           funding=0.0, close=100.0)


def planned(name, timeline, count=160, adverse=None):
    data = arrays(ORIGIN, np.full(count, 100.0))
    if adverse is not None:
        idx, value = adverse
        data["15m"].loc[idx, ["open", "low", "mark_open", "mark_low"]] = value
    cfg = load_settings()
    tape = Tape({SYMBOL: data}, cfg)
    policy = Capture(name, {SYMBOL: {tape.closes[index]: values for index, values in timeline.items()}}, tape.times)
    states = np.full(len(tape.times), Regime.SIDEWAYS, dtype=np.int8)
    for index, item in sorted(timeline.items()):
        states[index + 1:] = item.regime
    run, _ = replay(tape, policy, cfg, regime_at_open={SYMBOL: states}, audited=True)
    return tape, policy, run


def test_direction_filter_and_next_open_switch_flattens_before_new_entry():
    timeline = {15: row(Regime.BULL, -0.9), 31: row(Regime.BULL, 0.9),
                95: row(Regime.BEAR, -0.9), 111: row(Regime.BEAR, 0.9),
                127: row(Regime.BEAR, -0.9)}
    tape, policy, run = planned(R2, timeline)
    assert policy.intents[tape.closes[15]][SYMBOL].weight == 0
    assert policy.intents[tape.closes[111]][SYMBOL].weight == 0
    assert [trade["side"] for trade in run.trades] == ["long", "short"]
    first, second = run.trades
    assert first["fill_ms"] == tape.times[32] and first["exit_ms"] == tape.times[96]
    assert first["exit_reason"] == "regime_exit"
    assert second["fill_ms"] == tape.times[128]


def test_mean_reversion_only_from_flat_and_exits_after_24_completed_4h_bars():
    signals = {i: row() for i in range(15, 400, 16)}
    tape, _, run = planned(R2, signals, count=432)
    assert len(run.trades) == 1
    trade, = run.trades
    assert trade["fill_ms"] == tape.times[16]
    assert trade["exit_ms"] == tape.times[400]
    assert trade["exit_reason"] == "mr_time_stop"
    assert trade["holding_bars"] == 24 * 16 and run.counts["resizes"] == 0


@pytest.mark.parametrize("closing", [row(adx=26), row(Regime.BULL, 0.9)])
def test_mean_reversion_kill_switch_flattens_next_open(closing):
    tape, _, run = planned(R3, {15: row(), 95: closing})
    trade, = run.trades
    assert trade["exit_ms"] == tape.times[96]
    assert trade["exit_reason"] == "mr_kill"


def test_resting_2_5_atr_stop_precedes_mean_target_on_same_open():
    tape, _, run = planned(R2, {15: row(), 31: row(z=0.0, rsi=55)}, adverse=(32, 94.0))
    trade, = run.trades
    assert trade["exit_reason"] == "stop" and trade["exit_phase"] == "open"
    assert trade["exit_ms"] == tape.times[32]
    assert trade["net_pnl_usdt"] < 0


def test_fixed_mean_stop_uses_entry_reference_and_only_r2_can_short_a_range_rally():
    tape, _, run = planned(R2, {15: row(z=2.5, rsi=72)})
    assert run.trades[0]["side"] == "short"
    assert not planned(R3, {15: row(z=2.5, rsi=72)})[2].trades
    data = arrays(ORIGIN, np.full(40, 100.0))
    data["15m"].loc[16, ["low", "mark_low"]] = 94.0
    cfg = load_settings()
    tape = Tape({SYMBOL: data}, cfg)
    policy = RegimePolicy(R2, {SYMBOL: {tape.closes[15]: row()}}, tape.times)
    run, _ = replay(tape, policy, cfg, regime_at_open={SYMBOL: np.zeros(40, dtype="int8")})
    trade, = run.trades
    assert trade["exit_phase"] == "intrabar" and trade["exit_ms"] == tape.times[16]
    quantity = trade["entry_notional"] / (100 * 1.001)
    assert trade["gross_pnl_usdt"] == pytest.approx((95 - 100) * quantity)


def test_peak_cold_start_keeps_warm_indicators_but_uses_clean_cash():
    cfg = load_settings()
    origin = date("2021-07-01").value // 1_000_000
    study = Study(trend_input(origin), cfg)
    start = date("2021-11-10")
    cold, observed = study.simulate(R1, capital=300, start=start, end=date("2021-11-14"), audited=True)
    warm, _ = study.simulate(R1, capital=300)
    assert cold.times[0] == start.value // 1_000_000 and cold.capital == 300
    assert cold.trades[0]["fill_ms"] == cold.times[0]
    assert cold.equity[0] < 300
    assert warm.equity[np.searchsorted(warm.times, cold.times[0])] > cold.equity[0]
    assert cold.equity[-1] == pytest.approx(300 + sum(row["net_pnl_usdt"] for row in cold.trades))
    assert np.sum(observed[SYMBOL][1]) == pytest.approx(sum(row["funding_pnl"] for row in cold.trades))


def test_cli_still_rejects_any_2025_data():
    with pytest.raises(SealedDataError):
        main(["--end", "2025-01-01T08:00:00+08:00"])
