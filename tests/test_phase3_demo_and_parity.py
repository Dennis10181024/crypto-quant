from contextlib import closing
from dataclasses import replace
import json
import math

import pandas as pd
import pytest

from crypto_quant.config import BAR_MS, ROOT, SYMBOLS
from crypto_quant.engine import Bar
from crypto_quant.execution.adapters import BinanceFuturesDemoAdapter, BybitV5DemoAdapter, Fill, MockExchangeAdapter, Rules
from crypto_quant.execution.agent_supervisor import supervise
from crypto_quant.execution.ledger_db import Journal
from crypto_quant.execution.live_runner import Book, LiveRunner, verify_frozen
from crypto_quant.execution.market import FeedError
from crypto_quant.execution.parity_reconciler import compare, matching_constraint, report
from crypto_quant.oos_data import load_verified
from crypto_quant.oos_protocol import authorize
from crypto_quant.strategies.trend_strategies import Target


def instant(value):
    return pd.Timestamp(value).value // 1_000_000


@pytest.fixture(scope="module")
def official():
    market, _ = load_verified(authorize(True))
    return market


def initialize(tmp_path, official, start="2025-10-01T00:00:00Z"):
    journal = Journal(tmp_path / "demo.db")
    runner = LiveRunner(journal, MockExchangeAdapter(official))
    at = instant(start)
    runner.cycle(at + 5000)
    return journal, runner, at


def test_real_multiweek_demo_matches_frozen_backtest(official, tmp_path):
    journal, runner, start = initialize(tmp_path, official)
    with closing(journal):
        end = instant("2025-11-02T00:00:00Z")
        for utc in range(start + BAR_MS, end + 1, BAR_MS):
            runner.cycle(utc + 5000)
        result = report(compare(journal.path, runner.adapter.feed, now=end + 5000), tmp_path / "parity_report.md")
        assert result["signals"] >= 60 and result["expected_stops"] > 0 and result["order_keys"] > 5
        assert result["gate"] == "PASS", result
        assert result["signal_parity"] == result["order_parity"] == result["stop_parity"] == 100.0
        assert result["missed_stops"] == 0
        assert abs(result["demo_return"] - result["shadow_return"]) < 0.0001


def test_restart_rejects_duplicate_boundary_and_preserves_identical_sqlite_rows(official, tmp_path):
    journal, runner, start = initialize(tmp_path, official)
    with closing(journal):
        before = list(journal.db.iterdump())
        restarted = LiveRunner(journal, MockExchangeAdapter(official))
        result = restarted.cycle(start + 5500)
        assert result["status"] == "duplicate"
        assert list(journal.db.iterdump()) == before


def test_resting_stop_sets_cooldown_and_stays_in_database_until_score_reset(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        assert not book.pos
        bar = Bar(100, 100, 100, 100, 100, 100, 100, 100, 0, True, 1)
        book.add("BTCUSDT", 1, 1, bar, Target(.4, trail_gap=4., trail_close=100.), 0)
        assert book.stop_ids["BTCUSDT"].trigger == 96.
        stopped = replace(bar, low=95., mark_low=95.)
        assert book.intrabar(book.pos["BTCUSDT"], stopped, 0) == "stop"
        journal.state(at, book.export())
        assert json.loads(journal.meta()["state_json"])["cooldowns"]["BTCUSDT"] == 1
        fresh = Book(runner, journal.meta())
        for i, score, expected in ((1, .8, 0.0), (2, .24, 0.0), (3, .8, .4)):
            boundary = at + i * BAR_MS
            frame = pd.DataFrame([{"close_ms": boundary - 1, "close": 100., "atr": 1., "score": score,
                                   "vol": .5, "funding": 0.}])
            calculated = runner.decisions(fresh, boundary, {"BTCUSDT": frame})
            assert calculated["BTCUSDT"].weight == pytest.approx(expected)


def test_day_order_limit_notional_and_marked_leverage(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        runner.adapter.symbol_rules["BTCUSDT"] = Rules("0.01", "0.5")
        bar = Bar(100, 100, 100, 100, 100, 100, 100, 100, 0, True, 1)
        target = Target(.45, trail_gap=4., trail_close=100.)
        book.add("BTCUSDT", 1, 3.1, bar, target, 0)
        book.add("BTCUSDT", 1, .099, bar, target, 1)
        assert not book.pos
        for idx in range(2, 10):
            assert runner.order(book, "BTCUSDT", 1, .123, 100., idx, "manual-fixture", False).quantity == .12
        assert runner.order(book, "BTCUSDT", 1, .12, 100., 10, "daily-limit", False) is None
        assert runner.order(book, "BTCUSDT", -1, .01, 100., 10, "stop", True, protective=True) is not None
        assert journal.count_orders(book.run_id, at + 10 * BAR_MS) == 8


def test_step_valid_full_exit_can_clear_position_below_venue_entry_floor(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        price = 47822.5
        bar = Bar(price, price, price, price, price, price, price, price, 0., True, 1.)
        runner.adapter.symbol_rules["BTCUSDT"] = Rules("0.001", "0.1", 10.)
        book.add("BTCUSDT", 1, .001, bar, Target(.16, trail_gap=1000., trail_close=price), 0)
        book.pos["BTCUSDT"].qty = math.nextafter(.001, 0.)
        runner.adapter.symbol_rules["BTCUSDT"] = Rules("0.001", "0.1", 50.)
        book.reduce(book.pos["BTCUSDT"], .001, price, 1, "signal_exit", "open")
        assert not book.pos and not book.stop_ids
        exit_fill = journal.db.execute("SELECT * FROM orders_and_fills WHERE reason='signal_exit' AND status='filled'").fetchone()
        assert exit_fill["filled_qty"] == .001 and exit_fill["protective"]
        assert journal.count_orders(book.run_id, at + BAR_MS) == 1


def test_parity_constraint_must_match_observed_and_shadow_quantities():
    item = {"cause": "venue_step", "requested_qty": .01234, "allowed_qty": .012}
    assert matching_constraint([.012], [.01234], [item]) == "venue_step"
    assert matching_constraint([.011], [.01234], [item]) is None
    assert matching_constraint([.012], [.019], [item]) is None
    assert matching_constraint([], [.01234], [{**item, "cause": "marked_leverage_cap", "allowed_qty": 0}]) is None


@pytest.mark.parametrize("offset", [-1, 1])
def test_native_stop_uses_venue_fill_time_at_the_next_open(official, tmp_path, offset):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        bar = Bar(100, 100, 100, 100, 100, 100, 100, 100, 0., True, 1.)
        book.add("BTCUSDT", 1, 1, bar, Target(.4, trail_gap=4., trail_close=100.), 0)
        boundary = at + BAR_MS
        runner.adapter.remote = True
        runner.adapter.account = lambda: (295., 295., {})
        runner.adapter.stop_fill = lambda stop: Fill(stop.client_id, 1., 95., 0.05, boundary + offset)
        view = runner.close_previous(book, {"BTCUSDT": pd.DataFrame({"mark_close": [97.]})}, at, boundary, True)
        assert not book.pos and book.cooldowns["BTCUSDT"] == 1
        assert bool(view.pos) == (offset > 0)
        assert bool(view.cooldowns.get("BTCUSDT")) == (offset < 0)
        assert journal.db.execute("SELECT venue_ts_utc FROM orders_and_fills WHERE reason='stop'").fetchone()[0] == boundary + offset


def test_drawdown_stale_feed_and_three_consecutive_api_errors(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        book.cash = 255
        runner.snapshots(book, at + 1)
        assert journal.meta()["halt_flag"] == 1
        assert "15%" in journal.meta()["halt_reason"]
    stale = tmp_path / "stale"
    journal, runner, at = initialize(stale, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        def fail(*args):
            raise FeedError("closed 15m bar delayed")
        runner.adapter.feed.closed = fail
        with pytest.raises(FeedError):
            runner.cycle(at + BAR_MS + 181_000)
        assert "stale" in journal.meta()["halt_reason"]
    journal, runner, at = initialize(tmp_path / "errors", official, "2025-10-01T00:15:00Z")
    with closing(journal):
        runner.adapter.feed.closed = fail
        for i in range(3):
            with pytest.raises(FeedError):
                runner.cycle(at + BAR_MS + 5000 + i * 1000)
        assert journal.meta()["api_errors"] == 3
        assert "three consecutive" in journal.meta()["halt_reason"]


def test_frozen_hash_refuses_mutation_and_halts_existing_account(official, tmp_path):
    other = tmp_path / "shadow-files"
    paths = ("artifacts/oos/preregistered_protocol.md", "configs/phase1_snr.yaml",
             "src/crypto_quant/strategies/trend_strategies.py", "src/crypto_quant/trend_engine.py")
    for name in paths:
        dest = other / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT / name).read_bytes())
    assert verify_frozen(other) == verify_frozen()
    config = other / paths[1]
    config.write_bytes(config.read_bytes() + b"# changed")
    with pytest.raises(ValueError, match="hash mismatch"):
        verify_frozen(other)
    journal, runner, at = initialize(tmp_path, official)
    with closing(journal):
        runner.hashes = lambda: verify_frozen(other)
        with pytest.raises(ValueError, match="hash mismatch"):
            runner.cycle(at + BAR_MS + 5000)
        assert journal.meta()["halt_flag"]


def test_supervisor_can_only_halt_missing_stop_high_slippage(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        runner.snapshots(book, at + 1)
        journal.db.execute("UPDATE equity_snapshots SET btc_qty=.01 WHERE ts_utc=?", (at + 1,))
        runner.order(book, "BTCUSDT", 1, .2, 100, 0, "fixture", False)
        journal.db.execute("UPDATE orders_and_fills SET realized_slippage_bps=25 WHERE status='filled'")
        order_rows = list(map(tuple, journal.db.execute("SELECT * FROM orders_and_fills")))
        result = supervise(journal.path, tmp_path / "absent.md", tmp_path / "status.md", now=at + 10_000)
        assert any("missing protective stop" in s for s in result) and any("slippage" in s for s in result)
        assert journal.meta()["supervisor_halt"] == 1 and not journal.meta()["halt_flag"]
        assert list(map(tuple, journal.db.execute("SELECT * FROM orders_and_fills"))) == order_rows


def test_exchange_equity_reconciliation_does_not_double_count_slippage(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        bar = Bar(100, 100, 100, 100, 100, 100, 100, 100, 0., True, 1.)
        book.add("BTCUSDT", 1, 1, bar, Target(.4, trail_gap=4., trail_close=100.), 0)
        runner.adapter.remote = True
        runner.adapter.account = lambda: (299.50, 309.50, {"BTCUSDT": (1.0, 100.5, 110.5)})
        runner.reconciled(book, at)
        runner.snapshots(book, at + 1)
        latest = journal.db.execute("SELECT * FROM equity_snapshots WHERE ts_utc=?", (at + 1,)).fetchone()
        assert book.equity() == pytest.approx(309.50)
        assert latest["cash_usdt"] == pytest.approx(299.50)
        assert latest["unrealized_pnl"] == pytest.approx(10.00)


@pytest.mark.parametrize(("constructor", "env", "production"), [
    (BinanceFuturesDemoAdapter, "BINANCE", "https://fapi.binance.com/fapi/v1/order"),
    (BybitV5DemoAdapter, "BYBIT", "https://api.bybit.com/v5/order/create"),
])
def test_private_adapters_refuse_production_hosts_before_network(constructor, env, production, monkeypatch):
    monkeypatch.setenv(f"{env}_DEMO_API_KEY", "test-fixture")
    monkeypatch.setenv(f"{env}_DEMO_API_SECRET", "test-fixture")
    monkeypatch.delenv("I_UNDERSTAND_REAL_MONEY", raising=False)
    with pytest.raises(ValueError, match="interlock"):
        constructor(live_mainnet=True)
    adapter = constructor()
    with pytest.raises(RuntimeError, match="rejected non-demo"):
        adapter.exchange.fetch(production, "POST")
    monkeypatch.setenv("I_UNDERSTAND_REAL_MONEY", "YES")
    with pytest.raises(ValueError, match="only private demo"):
        constructor(live_mainnet=True)
