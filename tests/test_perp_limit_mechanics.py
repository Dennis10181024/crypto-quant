from collections import Counter
from contextlib import closing
from dataclasses import replace
import sqlite3

import numpy as np
import pandas as pd
import pytest

from crypto_quant.analytics import trade_metrics
from crypto_quant.config import BAR_MS, FUND_MS, START, load_settings
from crypto_quant.engine import E1, E2, E3, Tape, maker_through, simulate
from crypto_quant.pattern_db import export
from crypto_quant.strategy_snr import Candidates, Setup


def _market(ohlc, funding=0, marks=None, start=None):
    start = START.value // 1_000_000 + FUND_MS - 2 * BAR_MS if start is None else start
    times = start + np.arange(len(ohlc)) * BAR_MS
    bars = pd.DataFrame(ohlc, columns=["open", "high", "low", "close"], dtype=float)
    for name, prices in zip(["open", "high", "low", "close"], zip(*(marks or ohlc)), strict=True):
        bars[f"mark_{name}"] = prices
    bars = bars.assign(open_ms=times, close_ms=times + BAR_MS - 1, available=True, volume=100.0)
    rates = pd.DataFrame({"settlement_ms": [times[2]], "funding_rate": [funding]}) if funding else (
        pd.DataFrame({"settlement_ms": pd.Series(dtype=int), "funding_rate": pd.Series(dtype=float)}))
    return {"15m": bars, "funding": rates}


def _setup(tape, symbol="BTCUSDT", side=1, stop=None):
    return Setup(f"{symbol}-idea", symbol, 0, int(tape.closes[0]), side, 100, stop or (100 - side),
                 100 + 2 * side, 1, True)


@pytest.mark.parametrize(("side", "high", "low", "expected"), [
    (1, 102, 100, False), (1, 102, 99.981, False), (1, 102, 99.98, True),
    (-1, 100, 98, False), (-1, 100.019, 98, False), (-1, 100.02, 98, True),
])
def test_maker_penetration_boundary(side, high, low, expected):
    assert bool(maker_through(side, 100, high, low, 0.0002)) is expected


@pytest.mark.parametrize("opening", [98.8, 100])
def test_postonly_gap_or_equality_cancels(opening):
    config = load_settings()
    tape = Tape({"BTCUSDT": _market([(101, 102, 100.8, 101), (opening, 102, 98.5, 101), (101, 102, 100, 101)])},
                config)
    idea = _setup(tape)
    results = simulate(tape, [idea], config, variants=(E1,))
    assert results[E1].outcomes[idea.setup_id]["exit_reason"] == "post_only_cross"
    assert not results[E1].trades


def test_already_resting_order_cancels_if_next_open_crosses():
    config = load_settings()
    tape = Tape({"BTCUSDT": _market([(101, 102, 100.8, 101), (101, 102, 100, 101),
                                   (98, 102, 97, 99)])}, config)
    idea = _setup(tape)
    result = simulate(tape, [idea], config, variants=(E1,))[E1]
    assert result.outcomes[idea.setup_id]["exit_reason"] == "post_only_cross"
    assert not result.trades


def test_exactly_sixteen_eligible_order_bars():
    config = load_settings()
    untouched = (101, 102, 100, 101)
    penetrated = (101, 102, 99.5, 101)
    for active_bar in (16, 17):
        prices = [untouched] * 19
        prices[active_bar] = penetrated
        tape = Tape({"BTCUSDT": _market(prices)}, config)
        idea = _setup(tape)
        result = simulate(tape, [idea], config, variants=(E1,))[E1]
        assert result.outcomes[idea.setup_id]["filled"] is (active_bar == 16)
        if active_bar == 17:
            assert result.outcomes[idea.setup_id]["exit_reason"] == "expired"


def test_signal_cannot_trade_its_own_bar_and_entry_stop_precedes_target():
    config = load_settings()
    tape = Tape({"BTCUSDT": _market([(101, 104, 98.5, 103), (101, 104, 98.5, 103), (101, 102, 100, 101)])},
                config)
    idea = _setup(tape)
    trade = simulate(tape, [idea], config, variants=(E1,))[E1].trades[0]
    assert trade["fill_ms"] == tape.times[1] == trade["exit_ms"]
    assert trade["exit_reason"] == "stop"
    assert trade["net_pnl_usdt"] < 0


def test_held_position_stops_before_tp_and_uses_adverse_gap():
    config = load_settings()
    tape = Tape({"BTCUSDT": _market([(101, 102, 100.5, 101), (101, 102, 99.95, 101), (98, 104, 97.5, 103)])},
                config)
    trade = simulate(tape, [_setup(tape)], config, variants=(E1,))[E1].trades[0]
    qty = trade["entry_notional"] / 100
    assert trade["exit_reason"] == "stop"
    assert trade["gross_pnl_usdt"] == pytest.approx(qty * (98 - 100))
    assert trade["slippage_cost"] == pytest.approx(qty * 98 * 0.0005)


@pytest.mark.parametrize("side", [1, -1])
@pytest.mark.parametrize("hour", [0, 8, 16])
def test_settlement_charges_existing_position_with_correct_sign(side, hour):
    config = load_settings()
    begin = START.value // 1_000_000 + 86_400_000 + hour * 3_600_000 - 2 * BAR_MS
    prices = [(101, 101.5, 100.5, 101), (101, 101.3, 99.95, 100.1), (100.5, 101, 99.9, 100.7)]
    if side < 0:
        prices = [(200 - o, 200 - lo, 200 - hi, 200 - c) for o, hi, lo, c in prices]
    tape = Tape({"BTCUSDT": _market(prices, funding=0.001, start=begin)}, config)
    trade = simulate(tape, [_setup(tape, side=side)], config, variants=(E1,))[E1].trades[0]
    qty = trade["entry_notional"] / 100
    assert trade["funding_pnl"] == pytest.approx(-side * qty * prices[2][0] * 0.001)


def test_funding_at_entry_bar_open_does_not_charge_later_limit_fill():
    config = load_settings()
    tape = Tape({"BTCUSDT": _market([(101, 102, 100.5, 101), (101, 102, 100.5, 101),
                                   (101, 101.2, 99.95, 100.3)], funding=0.001)}, config)
    trade = simulate(tape, [_setup(tape)], config, variants=(E1,))[E1].trades[0]
    assert trade["fill_ms"] == tape.times[2]
    assert trade["funding_pnl"] == 0


def test_funds_from_same_cash_pool_and_check_pilot_minimum():
    config = load_settings()
    tape = Tape({symbol: _market([(101, 102, 100.5, 101), (101, 101.8, 99.95, 100.6),
                                 (101, 103, 100.05, 101)]) for symbol in ("BTCUSDT", "ETHUSDT")}, config)
    ideas = [_setup(tape, "BTCUSDT"), _setup(tape, "ETHUSDT")]
    for capital in (300, 1000):
        result = simulate(tape, ideas, config, capital=capital, variants=(E1,))[E1]
        assert sum(trade["entry_notional"] for trade in result.trades) <= capital
        assert 0 < result.max_close_leverage <= 1
        assert all(trade["entry_notional"] >= 10 for trade in result.trades)
        assert result.counts["min_notional"] == 1
    under = simulate(tape, ideas, config, capital=5, variants=(E1,))[E1]
    assert not under.trades and under.counts["min_notional"] == 2


def test_short_at_1x_is_liquidated_by_mark_even_without_trade_stop():
    config = load_settings()
    prices = [(99, 99.7, 98.7, 99.3), (99.5, 100.05, 98.7, 99.5), (201, 202, 199, 200)]
    marks = [*prices[:2], (201.5, 202, 199, 200)]
    tape = Tape({"BTCUSDT": _market(prices, marks=marks)}, config)
    result = simulate(tape, [_setup(tape, side=-1, stop=205)], config, capital=2000, variants=(E1,))[E1]
    trade = result.trades[0]
    assert trade["exit_reason"] == "liquidation"
    assert trade["insurance_credit"] > 0
    assert trade["net_pnl_usdt"] == pytest.approx(-trade["entry_notional"] - trade["maker_fees"])


def test_three_exits_reuse_identical_fill_and_partial_legs_count_as_one_trade():
    config = load_settings()
    prices = [(101, 102, 100.5, 101), (101, 101.3, 99.95, 100.6), (101, 102.07, 100.03, 101.6)]
    tape = Tape({"BTCUSDT": _market(prices)}, config)
    result = simulate(tape, [_setup(tape)], config)
    trades = [result[variant].trades[0] for variant in (E1, E2, E3)]
    assert len({(row["trade_id"], row["fill_ms"], row["entry_notional"]) for row in trades}) == 1
    partial = trades[1]
    assert partial["legs"] == 2 and partial["tp1_filled"]
    assert partial["exit_reason"] == "breakeven_stop" and partial["net_pnl_usdt"] > 0
    stats = trade_metrics([partial, {**partial, "trade_id": "flat", "net_pnl_usdt": 0, "net_r_multiple": 0},
                           {**partial, "trade_id": "loss", "net_pnl_usdt": -1e-11, "net_r_multiple": -1e-12}])
    assert stats["closed_trades"] == 3
    assert stats["win_rate"] == stats["breakeven_rate"] == stats["loss_rate"] == 1 / 3


def test_pattern_sqlite_preserves_numpy_boolean_and_unfilled_null(tmp_path):
    config = load_settings()
    prices = [(101, 102, 100.5, 101), (101, 101.3, 99.95, 100.6), (101, 102.07, 100.03, 101.6)]
    tape = Tape({"BTCUSDT": _market(prices)}, config)
    first = _setup(tape)
    missed = replace(first, setup_id="nonfill", entry=97, stop=96)
    setups = [first, missed]
    features = [{"setup_id": idea.setup_id, "symbol": idea.symbol, "side": "long",
                 "signal_time_utc": pd.Timestamp(idea.signal_ms, unit="ms", tz="UTC")} for idea in setups]
    group = Candidates(setups, features, [np.zeros((30, 8), dtype=np.float32)] * 2, Counter(), None)
    replay = simulate(tape, [first], config)[E1]
    export([group], tape, replay, config, tmp_path)
    with closing(sqlite3.connect(tmp_path / "snr_pattern_db.sqlite")) as connection:
        stored = connection.execute("SELECT e1_is_win_net, typeof(e1_is_win_net) FROM setups ORDER BY setup_id")
        assert stored.fetchall() == [(1, "integer"), (None, "null")]
