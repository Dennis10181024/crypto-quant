"""Compare the durable Demo journal with independent frozen-engine replay."""
from bisect import bisect_right
from collections import Counter, defaultdict
from contextlib import closing
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from tabulate import tabulate

from ..config import BAR_MS, ROOT, SYMBOLS, load_settings
from ..data_collector import atomic_bytes
from ..engine import Tape
from ..oos_replay import RecordingPolicy, scoped, seed_tape
from ..strategies.trend_strategies import T2_LO, TrendPolicy, four_hour_features
from .. import trend_engine
from .adapters import common_increment, order_quantity, round_step
from .ledger_db import has_table, read_only, warmup_segments
from .live_runner import MAX_ORDERS, verify_frozen
from .market import FOUR_HOURS, BinancePublic, Rules, boundary_for, iso, now_ms

OUT = ROOT / "artifacts" / "demo" / "parity_report.md"


def market_window(feed, anchor, start, end, *, segments=None):
    segments = segments or [(start, anchor)]
    earliest = min(a for _, a in segments)
    fitted = feed.warm(earliest, end // FOUR_HOURS * FOUR_HOURS, end - 1)
    closed = feed.closed(start, end)
    market, frames = {}, {}
    expected = np.arange(start, end, BAR_MS)
    for symbol in SYMBOLS:
        if not np.array_equal(closed[symbol].open_ms, expected):
            raise ValueError("Shadow 15m input does not cover the entire measured window")
        four = fitted[symbol]["four"]
        if not np.array_equal(four.open_ms, np.arange(earliest, end // FOUR_HOURS * FOUR_HOURS, FOUR_HOURS)):
            raise ValueError("Shadow warm-up and measured 4h interval are incomplete")
        rates = fitted[symbol]["funding"]
        windows = []
        for i, (effective, seed) in enumerate(segments):
            until = segments[i + 1][0] if i + 1 < len(segments) else end
            subset = four_hour_features(four.loc[four.open_ms >= seed], rates)
            windows.append(subset.loc[subset.close_ms.between(effective - 1, until - 2)])
        frames[symbol] = pd.concat(windows, ignore_index=True)
        market[symbol] = {"15m": closed[symbol], "funding": rates}
    return market, frames, fitted


def trace_shadow(market, frames, start, end, capital, slippage, specs=None):
    cfg = load_settings()
    tape = Tape(market, cfg)
    actual = []
    spec_orders = {}
    day_orders = Counter()
    # Rule snapshots come from the journal. Order quantities are generated independently
    # by the frozen ledger, with the venue filter applied before each simulated fill.
    timelines = {} if specs is None else {s: ([x[0] for x in rows], rows) for s, rows in specs.items()}

    def rules_at(symbol, at):
        times, rows = timelines.get(symbol, ((), ()))
        index = bisect_right(times, at) - 1
        return rows[index][1:] if index >= 0 else (None, None, None, None)

    class Scope:
        def __init__(self):
            self.start_ms = start

        def check(self, values):
            if len(values) and (min(values) < start or max(values) >= end):
                raise ValueError("Shadow input outside the journal replay window")

    seeded = seed_tape(tape, Scope())
    seeded.times = np.r_[seeded.times, end]
    seeded.closes = np.r_[seeded.closes, end + BAR_MS - 1]
    for symbol, fields in seeded.fields.items():
        close, mark = fields[3][-1], fields[7][-1]
        if not np.isfinite([close, mark]).all():
            raise ValueError("Terminal shadow mark is missing")
        seeded.fields[symbol] = tuple(np.r_[column, value] for column, value in zip(
            fields, (close, close, close, close, mark, mark, mark, mark, 0., True, np.nan), strict=True))
    policy = RecordingPolicy(TrendPolicy(T2_LO, {s: table[table.close_ms < end - 1] for s, table in frames.items()}))
    flows = []

    class TracedLedger(trend_engine.Ledger):
        def size(self, symbol, side, qty, ref, idx, reason, protective):
            at = int(self.times[idx])
            native, overlay, bid, ask = rules_at(symbol, at)
            if native is None or reason == "end_of_development":
                return qty
            quote = ask if side > 0 else bid
            notional_price = min(ref, quote if quote is not None else ref * (1 + side * slippage))
            sized = order_quantity(qty, notional_price, native, overlay, protective)
            key = (at, symbol, "buy" if side > 0 else "sell", reason)
            day = at // 86_400_000
            executable = sized.submit if protective or day_orders[day] < MAX_ORDERS else 0.
            if executable and not protective:
                day_orders[day] += 1
            spec_orders[key] = (sized.legal, sized.mainnet_would_reject)
            return executable

        def round_stop(self, position, idx):
            native, overlay, _, _ = rules_at(position.symbol, int(self.times[idx]))
            if native and position.stop is not None:
                tick = common_increment(native.tick, overlay.tick) if overlay else native.tick
                position.stop = round_step(position.stop, tick, up=True)

        def open_risk(self, position, bar, idx):
            exit_reason = super().open_risk(position, bar, idx)
            if not exit_reason:
                self.round_stop(position, idx)
            return exit_reason

        def add(self, symbol, side, quantity, bar, target, idx):
            p = self.pos.get(symbol)
            reason = "entry" if p is None else "resize_up"
            quantity = self.size(symbol, side, quantity, bar.open, idx, reason, False)
            if not quantity:
                return
            record = (0, 0) if p is None else (p.fees, p.slippage)
            super().add(symbol, side, quantity, bar, target, idx)
            held = self.pos[symbol]
            self.round_stop(held, idx)
            actual.append((int(self.times[idx]), symbol, "buy", reason,
                           quantity, held.fees - record[0], held.slippage - record[1]))

        def reduce(self, p, qty, ref, idx, reason, phase, discretionary=False):
            protective = reason in ("stop", "liquidation", "leverage_exit", "signal_exit")
            qty = self.size(p.symbol, -p.side, qty, ref, idx, reason, protective)
            if not qty:
                return
            if math.isclose(qty, p.qty, rel_tol=0, abs_tol=trend_engine.EPS):
                qty = p.qty
            fee, slip = p.fees, p.slippage
            super().reduce(p, qty, ref, idx, reason, phase, discretionary)
            actual.append((int(self.times[idx]), p.symbol, "sell", reason, qty, p.fees - fee, p.slippage - slip))

        def apply_funding(self, position, rate):
            previous = position.funding
            super().apply_funding(position, rate)
            if rate:
                flows.append(position.funding - previous)

    def guard(values):
        if min(values) < start - BAR_MS or max(values) >= end + BAR_MS:
            raise ValueError("Shadow clock outside boundaries")

    run = scoped(trend_engine.simulate_targets, guard_timestamps=guard, Ledger=TracedLedger,
                 eligible_targets=policy.eligible)(seeded, policy, capital, slippage, cfg.maintenance_margin)
    events = [row for row in actual if start <= row[0] < end]
    signals = {}
    for ts, targets in policy.recorded.items():
        for symbol, target in targets.items():
            row = policy.policy.rows[symbol][ts]
            signals[ts, symbol] = (target.weight, row.score, row.vol, row.atr, row.funding)
    return {"events": events, "signals": signals, "equity": float(run.equity[-2]), "funding": sum(flows),
            "spec_orders": spec_orders}


def matching_constraint(live, shadow, constraints):
    if len(shadow) != 1 or len(live) > 1:
        return None
    for item in constraints:
        if (item["cause"] in ("venue_step", "venue_notional")
                and math.isclose(shadow[0], item["requested_qty"], abs_tol=1e-9, rel_tol=1e-6)
                and ((not live and item["allowed_qty"] == 0.) or (live and math.isclose(
                    live[0], item["allowed_qty"], abs_tol=1e-9, rel_tol=1e-6)))):
            return item["cause"]
    return None


def compare(path, feed=None, *, now=None):
    check = verify_frozen()
    with closing(read_only(path)) as conn:
        meta = conn.execute("SELECT * FROM account_meta").fetchone()
        if meta is None or meta["frozen_code_sha256"] != check:
            raise ValueError("Demo journal does not match the frozen strategy")
        start, run_id = meta["started_utc"], meta["run_id"]
        closes = conn.execute("SELECT * FROM equity_snapshots WHERE run_id=? AND ts_utc>=? AND ts_utc % ? = ? "
                              "ORDER BY ts_utc", (run_id, start, BAR_MS, BAR_MS - 1)).fetchall()
        if not closes:
            return {"gate": "INSUFFICIENT", "run_id": run_id, "adapter": meta["adapter"],
                    "why": "No completed post-start heartbeat is available."}
        end = closes[-1]["ts_utc"] + 1
        segments = [(ts, anchor) for ts, anchor in warmup_segments(conn, meta) if ts < end]
        uncovered = max(0, (boundary_for(now_ms() if now is None else now) - end) // BAR_MS)
        columns = {r["name"] for r in conn.execute("PRAGMA table_info(orders_and_fills)")}
        telemetry = "stop_trigger_price" in columns
        stop_clock = "trigger_time_utc, venue_ts_utc" if telemetry else "venue_ts_utc"
        observed = conn.execute(f"SELECT *, CASE WHEN reason='stop' THEN COALESCE({stop_clock}, ts_utc) "
                                "ELSE ts_utc END AS execution_ms FROM orders_and_fills WHERE run_id=? AND "
                                "execution_ms>=? AND execution_ms<? AND status IN ('filled','partial') "
                                "ORDER BY execution_ms, rowid", (run_id, start, end)).fetchall()
        stored = conn.execute("SELECT * FROM signal_snapshots WHERE run_id=? AND timestamp_4h_utc>=? "
                              "AND timestamp_4h_utc<?", (run_id, start - 1, end - 1)).fetchall()
        funding, = conn.execute("SELECT COALESCE(SUM(cashflow_usdt),0) FROM funding_events "
                                "WHERE run_id=? AND settlement_utc>=? AND settlement_utc<?",
                                (run_id, start, end)).fetchone()
        specs = defaultdict(list)
        if has_table(conn, "execution_specs"):
            for r in conn.execute("SELECT * FROM execution_specs WHERE ts_utc>=? AND ts_utc<? ORDER BY ts_utc", (start, end)):
                native = Rules(**json.loads(r["native"]))
                overlay = Rules(**json.loads(r["mainnet"])) if r["mainnet"] is not None else None
                specs[r["symbol"]].append((r["ts_utc"], native, overlay, r["bid"], r["ask"]))
        recorded_specs = {}
        if specs and telemetry:
            for r in conn.execute("SELECT * FROM orders_and_fills WHERE run_id=? AND ts_utc>=? AND ts_utc<? "
                                  "AND reason IN ('entry','resize_up','resize_down','signal_exit') AND "
                                  "status IN ('intent','blocked','filled','partial') ORDER BY rowid", (run_id, start, end)):
                if r["venue_legal_qty"] is not None:
                    recorded_specs[r["ts_utc"], r["symbol"], r["side"], r["reason"]] = (
                        r["venue_legal_qty"], bool(r["mainnet_would_reject"]))
        audit = conn.execute("SELECT category,detail FROM audit WHERE ts_utc>=? AND ts_utc<? AND "
                             "category IN ('HALT_NEW_ENTRIES','api_error','late_decision') ORDER BY ts_utc",
                             (start, end)).fetchall()
        constraints = defaultdict(list)
        for row in conn.execute("SELECT ts_utc,detail FROM audit WHERE ts_utc>=? AND ts_utc<? AND "
                                "category='order_constraint'", (start, end)):
            item = json.loads(row["detail"])
            constraints[row["ts_utc"], item["symbol"], item["side"], item["reason"]].append(item)
        cached = {(row["symbol"], row["open_ms"]): json.loads(row["payload"]) for row in conn.execute(
            "SELECT symbol,open_ms,payload FROM candles WHERE interval='15m' AND open_ms>=? AND open_ms<?",
            (start, end))}
        previous_four = {(row["symbol"], row["open_ms"]): json.loads(row["payload"]) for row in conn.execute(
            "SELECT symbol,open_ms,payload FROM candles WHERE interval='4h' AND open_ms>=? AND open_ms<?",
            (min(a for _, a in segments), end - FOUR_HOURS + 1))}
        previous_funding = {(row["symbol"], row["source_ms"]): json.loads(row["payload"]) for row in conn.execute(
            "SELECT symbol,source_ms,payload FROM funding_source WHERE source_ms<?", (end,))}
    feed = feed or BinancePublic()
    market, frames, fitted = market_window(feed, meta["warmup_start"], start, end, segments=segments)
    feed_differences = []
    for symbol, inputs in market.items():
        for candle in inputs["15m"].itertuples():
            old = cached.get((symbol, candle.open_ms))
            if old is None or any(old[name] != getattr(candle, name) for name in (
                "open", "high", "low", "close", "mark_open", "mark_high", "mark_low", "mark_close")
                if not (old[name] is None and np.isnan(getattr(candle, name)))):
                feed_differences.append(f"{iso(candle.open_ms)} {symbol} candle source discrepancy")
        for row in fitted[symbol]["four"].itertuples():
            before = previous_four.get((symbol, row.open_ms))
            if before is None or any(before[key] != getattr(row, key) for key in ("open", "high", "low", "close")):
                feed_differences.append(f"{iso(row.open_ms)} {symbol} 4h source discrepancy")
        reference = {int(row.source_ms): row for row in fitted[symbol]["funding"].itertuples()}
        for (coin, ts), item in previous_funding.items():
            matched = reference.get(ts)
            if coin == symbol and (matched is None or item["funding_rate"] != matched.funding_rate
                                  or item["settlement_ms"] != matched.settlement_ms):
                feed_differences.append(f"{iso(ts)} {symbol} funding source discrepancy")
    feeds = 0 if not feed_differences else len(feed_differences)
    shadow = trace_shadow(market, frames, start, end, meta["initial_capital_usdt"], 0.0010, specs)
    realized = float(np.average([o["realized_slippage_bps"] for o in observed],
                      weights=[o["fill_price"] * o["filled_qty"] for o in observed])) if observed else None
    stressed = (trace_shadow(market, frames, start, end, meta["initial_capital_usdt"], max(0., realized) / 10_000, specs)
                if realized is not None else shadow)
    demo_signals = {(r["timestamp_4h_utc"], r["symbol"]):
                    ((None if r["action_reason"] in ("deadband", "unavailable") else r["capped_target_w"]),
                     r["score_S"], r["vol_ann"], r["atr24"], r["fr_72h_ann"])
                    for r in stored}
    shadow_signals = shadow["signals"]
    expected_symbols = {(ts, symbol) for ts in range((start + FOUR_HOURS - 1) // FOUR_HOURS * FOUR_HOURS,
                        end, FOUR_HOURS) for symbol in SYMBOLS}
    signal_keys = set(demo_signals) | set(shadow_signals) | {(ts - 1, s) for ts, s in expected_symbols}
    missing_signal, missing_timestamps = [], set()
    for ts, symbol in sorted(signal_keys):
        key = ts, symbol
        a, b = demo_signals.get(key), shadow_signals.get(key)
        if a is None or b is None or not np.allclose(
                [np.nan if v is None else v for v in a], [np.nan if v is None else v for v in b],
                equal_nan=True, rtol=0, atol=1e-10):
            missing_signal.append(f"{iso(ts)} {symbol} target demo={a} shadow={b}")
            missing_timestamps.add(ts)
    live_groups, replay_groups = defaultdict(list), defaultdict(list)
    for row in observed:
        at = row["execution_ms"]
        key = (at // BAR_MS * BAR_MS, row["symbol"], row["side"], row["reason"])
        live_groups[key].append(row["filled_qty"])
    for at, symbol, side, reason, qty, _, _ in shadow["events"]:
        replay_groups[at, symbol, side, reason].append(qty)
    keys = set(live_groups) | set(replay_groups)
    missed_stops = sum(max(0, len(replay_groups[k]) - len(live_groups[k])) for k in keys if k[-1] == "stop")
    differences, explained, bad_keys = [], [], set()
    for k in sorted(keys):
        live_qty, ref_qty = sorted(live_groups[k]), sorted(replay_groups[k])
        if len(live_qty) != len(ref_qty) or not np.allclose(live_qty, ref_qty, atol=1e-9, rtol=1e-6):
            discrepancy = f"{iso(k[0])} {k[1]} {k[2]} {k[3]} demo={live_qty} shadow={ref_qty}"
            known = specs.get(k[1], [])
            constraint = matching_constraint(live_qty, ref_qty, constraints[k]) if not known or k[0] < known[0][0] else None
            if constraint:
                explained.append(discrepancy + f" ({constraint})")
            else:
                differences.append(discrepancy)
            bad_keys.add(k)
    clock_count = len({ts for ts, _ in signal_keys})
    score = 100.0 * (1 - len(missing_timestamps) / clock_count) if clock_count else None
    pair_score = 100.0 * (1 - len(missing_signal) / len(signal_keys)) if signal_keys else None
    order_score = 100.0 * (1 - len(bad_keys) / len(keys)) if keys else None
    stop_keys = {k for k in keys if k[-1] == "stop"}
    stop_score = 100.0 * (1 - len(bad_keys & stop_keys) / len(stop_keys)) if stop_keys else None
    simulated_specs = {k: v for k, v in shadow["spec_orders"].items()
                       if k[-1] in ("entry", "resize_up", "resize_down", "signal_exit")}
    spec_keys = set(recorded_specs) | set(simulated_specs)
    spec_diffs = []
    for key in sorted(spec_keys):
        seen, expected = recorded_specs.get(key), simulated_specs.get(key)
        if (seen is None or expected is None or seen[1] != expected[1]
                or not math.isclose(seen[0], expected[0], rel_tol=1e-6, abs_tol=1e-9)):
            spec_diffs.append(f"{iso(key[0])} {key[1]} {key[2]} {key[3]} venue spec demo={seen} shadow={expected}")
    spec_score = 100.0 * (1 - len(spec_diffs) / len(spec_keys)) if spec_keys else None
    unexplained = len(differences)
    gate = ("PASS" if score == 100.0 and not missed_stops and realized is not None and realized <= 15.0
            and not unexplained and not spec_diffs and not feeds and not uncovered and any(k[-1] == "stop" for k in replay_groups) else
            "INSUFFICIENT" if not unexplained and not spec_diffs and not missing_signal and not feeds and not uncovered and (
                realized is None or (realized <= 15 and not any(k[-1] == "stop" for k in replay_groups))) else "FAIL")
    capital = meta["initial_capital_usdt"]
    demo_fees = sum(r["fee_usdt"] or 0.0 for r in observed)
    shadow_fees = sum(t[5] for t in shadow["events"])
    stop_slips = [r["stop_slippage_bps"] for r in observed if telemetry and r["stop_slippage_bps"] is not None]
    return {"gate": gate, "run_id": run_id, "adapter": meta["adapter"],
            "start": start, "end": end, "signal_parity": score, "signal_pair_parity": pair_score,
            "signal_parity_pct": score, "order_spec_parity": spec_score, "spec_order_samples": len(spec_keys),
            "fee_funding_attribution_diff": {"fee_usdt": demo_fees - shadow_fees,
                                              "funding_usdt": funding - shadow["funding"]},
            "realized_vs_modeled_slippage_bps": {"realized": realized, "modeled": 10.,
                                                  "difference": realized - 10. if realized is not None else None},
            "stop_slippage_bps": {"fills": len(stop_slips), "mean": float(np.mean(stop_slips)) if stop_slips else None,
                                  "p95": float(np.percentile(stop_slips, 95)) if stop_slips else None,
                                  "worst": max(stop_slips, default=None)},
            "warmup_anchors_utc": [{"effective": iso(ts), "anchor": iso(a)} for ts, a in segments],
            "order_parity": order_score, "stop_parity": stop_score, "uncovered_15m": uncovered,
            "signals": len(signal_keys), "signal_timestamps": clock_count, "order_keys": len(keys), "missed_stops": missed_stops,
            "explained_order_differences": len(explained), "unexplained_order_differences": unexplained,
            "expected_stops": sum(len(rows) for k, rows in replay_groups.items() if k[-1] == "stop"),
            "slippage_bps": realized, "demo_fees": demo_fees,
            "shadow_fees": shadow_fees, "demo_funding": funding,
            "shadow_funding": shadow["funding"], "demo_return": closes[-1]["total_equity_usdt"] / capital - 1,
            "shadow_return": shadow["equity"] / capital - 1, "realized_slippage_return": stressed["equity"] / capital - 1,
            "net_return_tracking_error": (closes[-1]["total_equity_usdt"] - shadow["equity"]) / capital,
            "realized_slippage_tracking_error": (closes[-1]["total_equity_usdt"] - stressed["equity"]) / capital,
            "diagnostics": [*missing_signal, *differences, *spec_diffs, *feed_differences],
            "constraints": explained,
            "audit": [r["category"] + " · " + r["detail"] for r in audit]}


def report(result, path=OUT):
    lines = ["# Phase 3 shadow parity", "", f"Gate **{result['gate']}**.", "",
             f"Run identity **{result['run_id']}** with adapter **{result['adapter']}**.", ""]
    if "why" in result:
        lines += [result["why"]]
    else:
        lines += [f"Measured UTC window {iso(result['start'])} to {iso(result['end'])} (exclusive).", "",
                  tabulate([[k, v] for k, v in result.items()
                            if k not in ("gate", "run_id", "adapter", "start", "end", "diagnostics", "constraints", "audit")],
                           headers=["Measure", "Observed"], tablefmt="github"), "",
                  "Slippage is notional-weighted. Shadow uses the frozen 10 bps model and a second replay at the "
                  "observed average adverse slippage, floored at zero. The last real marked equity is measured "
                  "before the shadow engine's synthetic terminal close. Signal parity requires every symbol at "
                  "each 4H timestamp to match. PASS also requires at least one observed reference stop, complete "
                  "bar provenance through the latest expected heartbeat, and no unexplained quantity or direction differences.",
                  "", "## Differences", "", *(["- " + s for s in result["diagnostics"]] or ["None recorded."]),
                  "", "## Venue constraints", "", *(["- " + s for s in result["constraints"]] or ["None recorded."]),
                  "", "## Runner events", "", *(["- " + s for s in result["audit"]] or ["None recorded."])]
    atomic_bytes(Path(path), ("\n".join(lines) + "\n").encode("utf-8-sig"))
    return result
