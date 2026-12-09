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
from crypto_quant.execution.market import BUFFER_MS, FeedError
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
    runner.cycle(at + BUFFER_MS)
    return journal, runner, at


def test_real_multiweek_demo_matches_frozen_backtest(official, tmp_path):
    journal, runner, start = initialize(tmp_path, official)
    with closing(journal):
        end = instant("2025-11-02T00:00:00Z")
        for utc in range(start + BAR_MS, end + 1, BAR_MS):
            runner.cycle(utc + BUFFER_MS)
        result = report(compare(journal.path, runner.adapter.feed, now=end + BUFFER_MS), tmp_path / "parity_report.md")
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
        result = restarted.cycle(start + BUFFER_MS + 500)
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
        event = journal.db.execute("SELECT venue_ts_utc,execution_phase FROM orders_and_fills WHERE reason='stop'").fetchone()
        assert tuple(event) == (boundary + offset, "venue_open" if offset > 0 else "venue")


def test_drawdown_stale_feed_and_three_consecutive_api_errors(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        runner = LiveRunner(journal, runner.adapter, catastrophe_drawdown=.25)
        book = Book(runner, journal.meta())
        book.cash = 225
        runner.snapshots(book, at + 1)
        assert journal.meta()["halt_flag"] == 1
        assert "25%" in journal.meta()["halt_reason"]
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
                runner.cycle(at + BAR_MS + BUFFER_MS + i * 1000)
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
            runner.cycle(at + BAR_MS + BUFFER_MS)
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


def test_v31_full_close_partial_fill_rearms_dust_stop(official, tmp_path, monkeypatch):
    journal, runner, _ = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        price = 47822.5
        bar = Bar(price, price, price, price, price, price, price, price, 0., True, 1.)
        symbol = "BTCUSDT"
        runner.adapter.symbol_rules[symbol] = Rules("0.001", "0.1", 50.)
        book.add(symbol, 1, .002, bar, Target(.4, trail_gap=1000., trail_close=price), 0)
        orders = []

        def fill(cid, symbol, direction, qty, reference, reduce_only, *, modeled):
            orders.append((qty, reduce_only))
            return Fill(cid, .001, reference, 0.)

        monkeypatch.setattr(runner.adapter, "market", fill)
        book.apply_targets({symbol: Target(0.)}, {symbol: bar}, 1)
        assert orders == [(.002, True)]
        assert book.pos[symbol].qty == .001
        assert list(runner.adapter.open_stops().values()) == [book.stop_ids[symbol]]
        assert book.stop_ids[symbol].quantity == .001
        book.apply_targets({symbol: Target(0.)}, {symbol: bar}, 2)
        assert orders[-1] == (.001, True) and not book.pos and not runner.adapter.open_stops()
        row = journal.db.execute("SELECT * FROM orders_and_fills WHERE reason='signal_exit' AND status='partial'").fetchone()
        assert row["continuous_target_qty"] == .002 and row["actual_filled_qty"] == .001


def test_v31_binance_demo_uses_mainnet_exchange_info(official, tmp_path, monkeypatch):
    monkeypatch.setenv("BINANCE_DEMO_API_KEY", "test-fixture")
    monkeypatch.setenv("BINANCE_DEMO_API_SECRET", "test-fixture")
    adapter = BinanceFuturesDemoAdapter()
    calls = []

    def exchange_info(endpoint):
        calls.append(endpoint)
        return {"symbols": [{"symbol": s, "filters": [
            {"filterType": "MARKET_LOT_SIZE", "stepSize": "0.001"},
            {"filterType": "PRICE_FILTER", "tickSize": "0.1"},
            {"filterType": "MIN_NOTIONAL", "notional": "50"}]} for s in SYMBOLS]}

    monkeypatch.setattr(adapter.feed, "request", exchange_info)
    adapter.symbol_rules = dict.fromkeys(SYMBOLS, Rules("0.0001", "0.01", 10.))
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        runner.adapter.mainnet_rules = adapter.refresh_mainnet_specs(at)
        runner.adapter.symbol_rules = adapter.symbol_rules
        assert adapter.refresh_mainnet_specs(at + BAR_MS)["BTCUSDT"] == Rules("0.001", "0.1", 50.)
        assert calls == ["exchangeInfo"]
        book = Book(runner, journal.meta())
        assert runner.order(book, "BTCUSDT", 1, .0019, 47_822.5, 0, "entry", False) is None
        assert runner.order(book, "BTCUSDT", 1, .0029, 47_822.5, 1, "entry", False).quantity == .002
        rows = journal.db.execute("SELECT * FROM orders_and_fills WHERE reason='entry' "
                                  "AND status IN ('blocked','filled') ORDER BY ts_utc").fetchall()
        assert [(r["continuous_target_qty"], r["venue_legal_qty"], r["actual_filled_qty"], r["mainnet_would_reject"])
                for r in rows] == [(.0019, 0., 0., 1), (.0029, .002, .002, 0)]
        assert [r["mainnet_rejection_reason"] for r in rows] == ["mainnet_min_notional", None]


def test_v31_warmup_matches_long_offline_oos_seed(official, tmp_path):
    from crypto_quant.execution.market import FOUR_HOURS
    from crypto_quant.execution.parity_reconciler import market_window
    from crypto_quant.oos_replay import load_warmup
    from crypto_quant.strategies.trend_strategies import four_hour_features

    journal, runner, at = initialize(tmp_path, official)
    with closing(journal):
        anchor = journal.meta()["warmup_start"]
        assert (at - anchor) // FOUR_HOURS >= 1000
        assert journal.meta()["warmup_start_utc"] == anchor
        _, shadow, _ = market_window(runner.adapter.feed, anchor, at, at + 168 * FOUR_HOURS)
        warmup = load_warmup()
        for symbol in SYMBOLS:
            rates = pd.concat([warmup[symbol]["funding"], official[symbol]["funding"]], ignore_index=True)
            full = pd.concat([warmup[symbol]["4h"], official[symbol]["4h"]], ignore_index=True)
            scores = shadow[symbol].set_index("close_ms").score
            offline = four_hour_features(full, rates).set_index("close_ms").loc[scores.index, "score"]
            assert len(scores) == 168 and offline.notna().all()
            assert (scores - offline).abs().max() < 1e-5
            assert ((scores >= .25) == (offline >= .25)).all()
            assert scores.loc[at - 1] == runner.frames[symbol].iloc[-1].score


def test_v31_drawdown_alert_does_not_halt_but_missing_stop_does(official, tmp_path, monkeypatch):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        book = Book(runner, journal.meta())
        book.cash = 253.5
        runner.snapshots(book, at + 1)
        assert not runner.halted()
        assert journal.db.execute("SELECT detail FROM audit WHERE category='drawdown_alert'").fetchone()
        notifications = []
        monkeypatch.setenv("DISCORD_WEBHOOK_URL", "test-fixture")
        monkeypatch.setattr("crypto_quant.execution.agent_supervisor.push", lambda url, message: notifications.append(message))
        assert not supervise(journal.path, tmp_path / "absent.md", tmp_path / "status.md", now=at + 2, notify=True)
        assert "15%" in notifications[0] and not runner.halted()
        book.cash = 238.5
        runner.snapshots(book, at + 3)
        assert "20%" in journal.db.execute("SELECT detail FROM audit WHERE category='drawdown_alert' "
                                          "ORDER BY ts_utc DESC LIMIT 1").fetchone()[0]
        assert not runner.halted()
        bar = Bar(100, 100, 100, 100, 100, 100, 100, 100, 0., True, 1.)
        book.add("BTCUSDT", 1, .2, bar, Target(.4, trail_gap=4., trail_close=100.), 1)
        stop = book.stop_ids["BTCUSDT"]
        runner.adapter.cancel_stop(stop)
        runner.protect(book, "BTCUSDT", at + 2 * BAR_MS, 100.)
        assert runner.halted() and "server stop is missing" in journal.meta()["halt_reason"]


def test_v31_native_partial_stop_records_real_trigger_and_rearms(official, tmp_path):
    journal, runner, at = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        symbol = "BTCUSDT"
        book = Book(runner, journal.meta())
        price = 47_822.5
        bar = Bar(price, price, price, price, price, price, price, price, 0., True, 1.)
        runner.adapter.symbol_rules[symbol] = Rules("0.001", "0.1", 50.)
        book.add(symbol, 1, .002, bar, Target(.4, trail_gap=1000., trail_close=price), 0)
        stop = book.stop_ids[symbol]
        runner.adapter.cancel_stop(stop)
        runner.adapter.remote = True
        runner.adapter.account = lambda: (296., 296., {symbol: (.001, price, stop.trigger - 8)})
        runner.adapter.stop_fill = lambda request: Fill(request.client_id, .001, stop.trigger - 8, .025, at + 1100, at + 1000)
        runner.reconciled(book, at + BAR_MS)
        live = runner.adapter.open_stops()
        assert runner.halted() and book.pos[symbol].qty == .001 and book.cooldowns[symbol] == 1
        assert live[book.stop_ids[symbol].client_id].quantity == .001
        recorded = journal.db.execute("SELECT * FROM orders_and_fills WHERE reason='stop'").fetchone()
        assert recorded["trigger_time_source"] == "venue_trigger"
        assert (recorded["stop_trigger_price"], recorded["trigger_time_utc"], recorded["actual_fill_price"]) == (
            stop.trigger, at + 1000, stop.trigger - 8)
        assert recorded["stop_slippage_bps"] == pytest.approx(8 / stop.trigger * 10_000)


def test_v31_shadow_replays_overlay_rounding_with_stateful_sizes(official, tmp_path):
    adapter = MockExchangeAdapter(official)
    adapter.symbol_rules = {s: Rules("0.0001", "0.01", 10.) for s in SYMBOLS}
    adapter.mainnet_rules = {"BTCUSDT": Rules("0.001", "0.1", 50.), "ETHUSDT": Rules("0.001", "0.01", 20.)}
    start, end = instant("2025-10-01T00:00:00Z"), instant("2025-10-09T00:00:00Z")
    with closing(Journal(tmp_path / "overlay.db")) as journal:
        runner = LiveRunner(journal, adapter)
        for at in range(start, end + 1, BAR_MS):
            runner.cycle(at + BUFFER_MS)
        result = compare(journal.path, adapter.feed, now=end + BUFFER_MS)
        assert result["spec_order_samples"] >= 4 and result["order_keys"] >= 2
        assert result["signal_parity_pct"] == result["order_spec_parity"] == result["order_parity"] == 100., result
        assert result["fee_funding_attribution_diff"] == pytest.approx({"fee_usdt": 0., "funding_usdt": 0.})
        assert result["realized_vs_modeled_slippage_bps"]["difference"] == pytest.approx(0.)
        attribution = result["fee_funding_equity_attribution"]
        assert attribution["reconciled"] and attribution["unattributed_equity_delta_usdt"] == pytest.approx(0.)
        assert not attribution["order_deltas"] and not attribution["funding_deltas"]
        assert result["native_stop_samples"] == 0 and result["live_readiness_gate"] == "INSUFFICIENT"
        assert journal.db.execute("SELECT 1 FROM orders_and_fills WHERE status='filled' "
                                  "AND continuous_target_qty>venue_legal_qty LIMIT 1").fetchone()
        assert journal.db.execute("SELECT COUNT(*) FROM decision_quantities").fetchone()[0] >= 90


def test_v31_paper_overlay_enabled_by_default_and_can_be_disabled(official, monkeypatch):
    from crypto_quant.execution.adapters import LocalLivePaperAdapter

    feed = MockExchangeAdapter(official).feed
    specs = dict.fromkeys(SYMBOLS, Rules("0.001", "0.1", 50.))
    calls = []
    monkeypatch.setattr(feed, "rules", lambda: calls.append(True) or specs)
    paper = LocalLivePaperAdapter(feed)
    paper.start()
    at = instant("2025-10-01T00:15:00Z")
    assert paper.refresh_mainnet_specs(at) == specs
    assert paper.refresh_mainnet_specs(at + BAR_MS) == specs and len(calls) == 1
    plain = LocalLivePaperAdapter(feed, mainnet_spec_overlay=False)
    plain.start()
    assert plain.refresh_mainnet_specs(at) == {} and len(calls) == 1


def test_v31_unverified_stop_after_partial_entry_attempts_reduce_only_flatten(official, tmp_path, monkeypatch):
    journal, runner, _ = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        symbol = "BTCUSDT"
        book = Book(runner, journal.meta())
        runner.adapter.remote = True
        calls = []

        def market(cid, symbol, direction, qty, reference, reduce_only, *, modeled):
            calls.append((qty, reduce_only))
            return Fill(cid, qty if reduce_only else qty / 2, reference, 0.)

        def unavailable():
            raise RuntimeError("stop confirmation unavailable")

        monkeypatch.setattr(runner.adapter, "market", market)
        monkeypatch.setattr(runner.adapter, "open_stops", unavailable)
        price = 47_822.5
        bar = Bar(price, price, price, price, price, price, price, price, 0., True, 1.)
        with pytest.raises(RuntimeError, match="stop confirmation unavailable"):
            book.add(symbol, 1, .002, bar, Target(.4, trail_gap=1000., trail_close=price), 0)
        assert calls == [(.002, False), (.001, True)]
        assert not book.pos and runner.halted()


def test_v31_equity_attribution_explains_costs_and_surfaces_missing_cash():
    from crypto_quant.execution.parity_reconciler import execution_attribution

    fill = {"symbol": "BTCUSDT", "filled_qty": 1., "fee_usdt": .5}
    fills = [{**fill, "execution_ms": 0, "side": "buy", "reason": "entry", "ref_open_price": 100., "fill_price": 101.},
             {**fill, "execution_ms": BAR_MS, "side": "sell", "reason": "stop", "ref_open_price": 105., "fill_price": 104.}]
    shadow = {"events": [(0, "BTCUSDT", "buy", "entry", 1., .2, .4),
                         (BAR_MS, "BTCUSDT", "sell", "stop", 1., .2, .4)],
              "equity": 304.8, "gross_equity": 305., "funding": 1., "funding_events": {(0, "BTCUSDT"): 1.}}
    mark = {s: {"15m": pd.DataFrame({"mark_close": [105.]})} for s in SYMBOLS}
    close = {"btc_qty": 0., "eth_qty": 0., "total_equity_usdt": 302.5}
    funding = {(0, "BTCUSDT"): .5}
    result = execution_attribution(fills, funding, close, mark, shadow, 300.)
    assert result["reconciled"] and result["unattributed_equity_delta_usdt"] == pytest.approx(0.)
    assert result["fee_delta_usdt"] == pytest.approx(.6)
    assert result["execution_slippage_delta_usdt"] == pytest.approx(1.2)
    assert result["funding_delta_usdt"] == pytest.approx(-.5)
    assert len(result["order_deltas"]) == 2 and len(result["funding_deltas"]) == 1
    close["total_equity_usdt"] -= .1
    assert not execution_attribution(fills, funding, close, mark, shadow, 300.)["reconciled"]


def test_v31b_stateful_bookticker_parity_and_tamper_detection(official, tmp_path):
    from crypto_quant.execution.adapters import HistoricalFeed, LocalLivePaperAdapter

    class BookTicker(LocalLivePaperAdapter):
        def prepare_quotes(self):
            opening = self.feed.opening(self.boundary)
            self.quotes = {s: (bar.open * .9999, bar.open * 1.0001) for s, bar in opening.items()}

    feed = HistoricalFeed(official)
    feed.rules = lambda: {"BTCUSDT": Rules("0.001", "0.1", 50.), "ETHUSDT": Rules("0.001", "0.01", 20.)}
    adapter = BookTicker(feed)
    start, end = instant("2025-10-01T00:00:00Z"), instant("2025-10-22T00:00:00Z")
    with closing(Journal(tmp_path / "paper.db")) as journal:
        runner = LiveRunner(journal, adapter, capital=1500)
        for at in range(start, end + 1, BAR_MS):
            adapter.boundary = at
            runner.cycle(at + BUFFER_MS)
        path = tmp_path / "parity.md"
        baseline = report(compare(journal.path, feed, now=end + BUFFER_MS), path)
        assert baseline["order_parity"] < 100., baseline
        assert baseline["gate"] != "FAIL", baseline
        assert baseline["shadow_order_drift_count"] > 0
        assert baseline["signal_parity_pct"] == baseline["order_spec_parity"] == baseline["action_parity_pct"] == 100.
        assert baseline["fee_funding_equity_attribution"]["reconciled"]
        assert baseline["net_return_tracking_error"] != 0. and baseline["slippage_bps"] < 10.
        assert not supervise(journal.path, path, tmp_path / "status.md", now=end + BUFFER_MS)
        assert not journal.meta()["supervisor_halt"]

        row = journal.db.execute("SELECT rowid,venue_legal_qty FROM orders_and_fills WHERE status='filled' AND reason='entry' LIMIT 1").fetchone()
        journal.db.execute("UPDATE orders_and_fills SET venue_legal_qty=venue_legal_qty+.001 WHERE rowid=?", (row["rowid"],))
        tampered = compare(journal.path, feed, now=end + BUFFER_MS)
        assert tampered["gate"] == "FAIL" and tampered["order_spec_parity"] < 100.
        journal.db.execute("UPDATE orders_and_fills SET venue_legal_qty=? WHERE rowid=?", (row["venue_legal_qty"], row["rowid"]))
        journal.db.execute("UPDATE equity_snapshots SET total_equity_usdt=total_equity_usdt+.50 WHERE ts_utc=?", (end - 1,))
        cash_gap = report(compare(journal.path, feed, now=end + BUFFER_MS), path)
        attribution = cash_gap["fee_funding_equity_attribution"]
        assert cash_gap["gate"] == "FAIL" and not attribution["reconciled"]
        assert attribution["unattributed_demo_equity_delta_usdt"] == pytest.approx(.50)
        assert "shadow parity mismatch" in supervise(journal.path, path, tmp_path / "status.md", now=end + BUFFER_MS)
        assert journal.meta()["supervisor_halt"]


def test_v31b_halt_visibility_and_audited_offline_resume(official, tmp_path, capsys, monkeypatch):
    import sqlite3
    from crypto_quant.demo_bot import main
    from crypto_quant.execution.ledger_db import exclusive_runner

    journal, runner, start = initialize(tmp_path, official, "2025-10-01T00:15:00Z")
    with closing(journal):
        resumed_at = start + 2 * BAR_MS
        runner.cycle(resumed_at + BUFFER_MS)
        previous = journal.meta()["halt_reason"]
        assert previous == "missed 15m heartbeat; retrospective entries disabled"
        journal.db.execute("UPDATE account_meta SET supervisor_halt=1, supervisor_reason='prior watchdog check', api_errors=2, phase='executing'")
        notices = []
        monkeypatch.setenv("DISCORD_WEBHOOK_URL", "test-fixture")
        monkeypatch.setattr("crypto_quant.execution.agent_supervisor.push", lambda _, msg: notices.append(msg))
        out = tmp_path / "daily_status.md"
        supervise(journal.path, tmp_path / "none.md", out, now=resumed_at + BUFFER_MS, notify=True)
        status = out.read_text(encoding="utf-8-sig")
        assert previous in status and "prior watchdog check" in status and previous in notices[0]
        args = ["--db", str(journal.path), "--clear-halt"]
        with pytest.raises(SystemExit):
            main(args + ["--reason", " "])
        with exclusive_runner(journal.path), pytest.raises(SystemExit):
            main(args + ["--reason", "runner still locked"])
        assert not journal.db.execute("SELECT 1 FROM audit WHERE category='operator_resume'").fetchone()
        with monkeypatch.context() as patch:
            def mismatch():
                raise ValueError("frozen hash mismatch")
            patch.setattr("crypto_quant.demo_bot.verify_frozen", mismatch)
            with pytest.raises(SystemExit):
                main(args + ["--reason", "invalid frozen code"])
        assert main(args + ["--reason", "verified flat after laptop wake", "--adapter", "binance-demo"]) == 0
        meta = journal.meta()
        assert not meta["halt_flag"] and not meta["supervisor_halt"] and not meta["api_errors"]
        assert meta["halt_reason"] is None and meta["supervisor_reason"] is None and meta["phase"] == "ready"
        assert "demo-once" in capsys.readouterr().out
        record = journal.db.execute("SELECT detail FROM audit WHERE category='operator_resume'").fetchone()
        detail = json.loads(record[0])
        assert detail["reason"] == "verified flat after laptop wake"
        assert detail["prior_halt_reason"] == previous and detail["prior_supervisor_reason"] == "prior watchdog check"
        with pytest.raises(sqlite3.IntegrityError):
            journal.db.execute("DELETE FROM audit WHERE category='operator_resume'")
        journal.db.execute("UPDATE account_meta SET halt_flag=1, state_json=?", (json.dumps({"pending_buy": {}}),))
        with pytest.raises(SystemExit):
            main(args + ["--reason", "unresolved buy acknowledgement"])
        assert journal.meta()["halt_flag"] and journal.db.execute("SELECT COUNT(*) FROM audit WHERE category='operator_resume'").fetchone()[0] == 1


def test_v31b_own_equity_uses_actual_opening_balance_and_own_funding_events():
    from crypto_quant.execution.parity_reconciler import execution_attribution

    close = {"btc_qty": 0., "eth_qty": 0., "total_equity_usdt": 300.03}
    mark = {s: {"15m": pd.DataFrame({"mark_close": [100.]})} for s in SYMBOLS}
    shadow = {"events": [], "equity": 299.5, "gross_equity": 300., "funding": -.5,
              "funding_events": {(0, "BTCUSDT"): -.5}}
    actual = execution_attribution([], {}, close, mark, shadow, 300., demo_opening_equity=300.03)
    assert actual["reconciled"] and actual["unattributed_demo_equity_delta_usdt"] == pytest.approx(0.)
    assert actual["starting_equity_delta_usdt"] == pytest.approx(.03)
    assert actual["funding_delta_usdt"] == pytest.approx(.5)


@pytest.mark.parametrize("failure", ["typed", "code", "message", "unrelated", "different_code"])
def test_binance_demo_start_retries_already_isolated_symbols(failure, monkeypatch):
    from unittest.mock import Mock
    import ccxt

    monkeypatch.setenv("BINANCE_DEMO_API_KEY", "test-fixture")
    monkeypatch.setenv("BINANCE_DEMO_API_SECRET", "test-fixture")
    adapter = BinanceFuturesDemoAdapter()
    errors = {"typed": ccxt.MarginModeAlreadySet("already configured"),
              "code": ccxt.ExchangeError('{"code":-4046}'),
              "message": ccxt.ExchangeError("No need to change margin type."),
              "unrelated": ccxt.AuthenticationError("invalid test-fixture credential"),
              "different_code": ccxt.ExchangeError('{"code":-40460}')}
    exchange = Mock()
    exchange.fetch_positions.return_value = []
    exchange.set_position_mode.side_effect = ccxt.ExchangeError('{"code":-4059}')
    exchange.set_margin_mode.side_effect = errors[failure]
    exchange.set_leverage.return_value = {"leverage": 1}
    exchange.market.return_value = {"contractSize": 1, "limits": {"cost": {"min": 50.}},
                                    "info": {}, "precision": {"amount": .001, "price": .1}}
    adapter.exchange = exchange
    if failure in ("unrelated", "different_code"):
        with pytest.raises(type(errors[failure])) as raised:
            adapter.start()
        assert raised.value is errors[failure]
        exchange.set_leverage.assert_not_called()
    else:
        adapter.start()
        assert set(adapter.symbol_rules) == set(SYMBOLS)
        for name in adapter.names.values():
            exchange.set_margin_mode.assert_any_call("isolated", name)
            exchange.set_leverage.assert_any_call(1, name)


def test_native_discord_push_identifies_the_application(monkeypatch):
    from unittest.mock import MagicMock
    from crypto_quant.execution import agent_supervisor

    opener = MagicMock()
    monkeypatch.setattr("urllib.request.build_opener", lambda *_: opener)
    agent_supervisor.push("https://discord.com/api/webhooks/example/mock-token", "test status")
    request = opener.open.call_args.args[0]
    assert request.get_method() == "POST"
    assert request.get_header("Content-type") == "application/json"
    assert request.get_header("User-agent") == "DiscordBot (https://github.com/Dennis10181024/crypto-quant, 3.1c)"


@pytest.mark.parametrize(("margin_type", "leverage", "valid"), [
    ("ISOLATED", "1", True), ("CROSSED", "1", False), ("ISOLATED", "2", False),
])
def test_binance_demo_checks_open_v3_position_against_symbol_config(margin_type, leverage, valid, monkeypatch):
    from unittest.mock import Mock

    monkeypatch.setenv("BINANCE_DEMO_API_KEY", "test-fixture")
    monkeypatch.setenv("BINANCE_DEMO_API_SECRET", "test-fixture")
    adapter = BinanceFuturesDemoAdapter()
    exchange = Mock()
    # CCXT cannot extract leverage from a Binance positionRisk V3 row.
    exchange.fetch_positions.return_value = [{"symbol": "ETH/USDT:USDT", "contracts": .016, "side": "long",
        "hedged": False, "marginMode": "isolated", "leverage": None, "entryPrice": 1424.,
        "markPrice": 1425., "unrealizedPnl": .016}]
    exchange.fapiPrivateGetSymbolConfig.return_value = [{"symbol": "ETHUSDT", "marginType": margin_type,
                                                        "leverage": leverage}]
    exchange.fetch_balance.return_value = {"USDT": {"total": 5000.016}}
    exchange.market.return_value = {"contractSize": 1, "limits": {"cost": {"min": 20.}},
                                    "info": {}, "precision": {"amount": .001, "price": .01}}
    adapter.exchange = exchange
    if valid:
        adapter.start()
        assert adapter.account() == (5000., 5000.016, {"ETHUSDT": (.016, 1424., 1425.)})
    else:
        with pytest.raises(RuntimeError, match="isolated 1x"):
            adapter.start()
        with pytest.raises(RuntimeError, match="isolated 1x"):
            adapter.account()


def test_duplicate_heartbeat_verifies_fresh_private_start_without_replaying(official, tmp_path, monkeypatch):
    journal, _, start = initialize(tmp_path, official)
    with closing(journal):
        existing = list(journal.db.iterdump())
        adapter = MockExchangeAdapter(official)
        adapter.remote = True
        calls = []
        start_adapter = adapter.start

        def record_start():
            calls.append(True)
            start_adapter()

        monkeypatch.setattr(adapter, "start", record_start)
        restarted = LiveRunner(journal, adapter)
        assert restarted.cycle(start + BUFFER_MS + 500) == {"status": "duplicate", "boundary": start, "startup_verified": True}
        assert restarted.cycle(start + BUFFER_MS + 1000)["status"] == "duplicate"
        assert calls == [True]
        assert list(journal.db.iterdump()) == existing


@pytest.mark.parametrize("missing", ["opening", "closed"])
def test_private_15m_snapshot_waits_for_open_and_final_close(official, tmp_path, monkeypatch, missing):
    adapter = MockExchangeAdapter(official)
    adapter.remote = True  # Exercise the real autocommit path.
    adapter.risk_marks = {}
    monkeypatch.setattr(adapter, "account", lambda: (300., 300., {}), raising=False)
    feed = adapter.feed
    start = instant("2025-10-01T00:15:00Z")
    at = start + BAR_MS
    opening, closed = feed.opening, feed.closed
    early = False
    calls = []

    def observed_open(boundary):
        calls.append("opening")
        if early and missing == "opening":
            raise FeedError("New opening print unavailable")
        return opening(boundary)

    def observed_closed(lo, hi):
        calls.append("closed")
        if early and missing == "closed":
            raise FeedError("Closed data unavailable")
        frames = closed(lo, hi)
        if early and hi == at:
            frames["BTCUSDT"].loc[0, ["close", "mark_close"]] *= .99
        return frames

    monkeypatch.setattr(feed, "opening", observed_open)
    monkeypatch.setattr(feed, "closed", observed_closed)
    with closing(Journal(tmp_path / "private_retry.db")) as journal:
        runner = LiveRunner(journal, adapter)
        assert runner.cycle(start + BUFFER_MS)["status"] == "ok"
        calls.clear()
        early = True
        with pytest.raises(FeedError):
            runner.cycle(at + BUFFER_MS)
        rows = "SELECT payload FROM candles WHERE interval='15m' AND open_ms=? ORDER BY symbol"
        assert journal.db.execute(rows, (start,)).fetchall() == []
        assert journal.meta()["last_boundary"] == start
        assert calls == (["opening"] if missing == "opening" else ["opening", "closed"])

        early = False
        assert runner.cycle(at + BUFFER_MS + 5000)["status"] == "ok"
        cached = [json.loads(row[0]) for row in journal.db.execute(rows, (start,))]
        final = closed(start, at)
        assert len(cached) == len(SYMBOLS)
        for symbol, row in zip(SYMBOLS, cached):
            for field in ("open", "high", "low", "close", "mark_open", "mark_high", "mark_low", "mark_close"):
                assert row[field] == final[symbol].iloc[0][field]
        result = compare(journal.path, feed, now=at + BUFFER_MS + 5000)
        assert not any("source discrepancy" in item for item in result["diagnostics"])


def test_demo_clock_respects_binance_buffer_with_fast_windows_clock(monkeypatch):
    from crypto_quant import demo_bot
    from crypto_quant.execution.market import BUFFER_MS, BinancePublic, boundary_for

    boundary = instant("2026-12-10T04:15:00Z")
    assert BUFFER_MS == 20_000
    exchange_times = iter((boundary + 5_000, boundary + 10_000, boundary + 19_999, boundary + 20_000))
    feed = BinancePublic()
    monkeypatch.setattr(feed, "request", lambda endpoint: {"serverTime": next(exchange_times)} if endpoint == "time" else {})
    monkeypatch.setattr(demo_bot, "now_ms", lambda: boundary + 60_000)
    clock = demo_bot.CycleClock(feed)
    assert [boundary_for(clock.now()) for _ in range(4)] == [boundary - BAR_MS] * 3 + [boundary]

    def offline(endpoint):
        raise FeedError("Server clock unavailable")

    monkeypatch.setattr(feed, "request", offline)
    assert boundary_for(clock.now()) == boundary
    assert demo_bot.CycleClock(feed).now() == boundary + 60_000
