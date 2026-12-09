"""Demo execution CLI. Local paper mode uses public market data without API keys."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import time

from .config import BAR_MS, ROOT, SYMBOLS
from .data_collector import atomic_bytes
from .execution.adapters import BinanceFuturesDemoAdapter, BybitV5DemoAdapter, LocalLivePaperAdapter
from .execution.environment import load_env
from .execution.ledger_db import Journal, exclusive_runner
from .execution.live_runner import DB_DEFAULT, WARMUP_BARS, LiveRunner, verify_frozen
from .execution.market import BUFFER_MS, FOUR_HOURS, FeedError, boundary_for, iso, now_ms


class CycleClock:
    def __init__(self, feed):
        self.server_time = getattr(feed, "server_time", None)
        self.anchor = None

    def now(self):
        if self.server_time is not None:
            try:
                stamp = self.server_time()
            except FeedError:
                pass
            else:
                self.anchor = stamp, time.monotonic_ns()
                return stamp
        local = now_ms()
        if self.anchor is None:
            return local
        # During an outage, keep the last exchange clock moving without applying Windows clock jumps.
        stamp, sampled = self.anchor
        return min(local, stamp + (time.monotonic_ns() - sampled) // 1_000_000)


def smoke(path, runner, result, observed_now):
    adapter = runner.adapter
    if adapter.name != "local-paper":
        raise ValueError("Public live-feed smoke reports apply to local-paper only")
    warm = runner.journal.db.execute("SELECT symbol, COUNT(*) AS n, MAX(open_ms) AS last_open FROM candles "
                                     "WHERE interval='4h' GROUP BY symbol").fetchall()
    newest = runner.journal.db.execute("SELECT symbol, MAX(open_ms) AS last_open FROM candles "
                                       "WHERE interval='15m' GROUP BY symbol").fetchall()
    specs = runner.journal.db.execute("SELECT symbol,mainnet,mainnet_specs_at_utc FROM execution_specs "
                                      "WHERE ts_utc=? ORDER BY symbol", (result["boundary"],)).fetchall()
    if ({r["symbol"] for r in warm if r["n"] >= WARMUP_BARS} != set(SYMBOLS)
            or {r["symbol"] for r in specs if r["mainnet"] and r["mainnet_specs_at_utc"] is not None} != set(SYMBOLS)):
        raise RuntimeError("Smoke verification needs a full closed 4H warm-up and public exchangeInfo for both symbols")
    lines = ["# Phase 3.1 Binance live-feed smoke", "",
             f"**PASS** at {iso(observed_now)} UTC using public Binance USDⓈ-M data and the local paper adapter.", "",
             f"- Heartbeat boundary {iso(result['boundary'])}.",
             f"- Saved warm-up anchor {iso(runner.journal.meta()['warmup_start_utc'])}.",
             f"- Frozen strategy SHA-256 {runner.code_hash}.",
             f"- Initial capital {runner.capital:.2f} USDT. Observed paper equity {result['equity']:.4f} USDT.",
             f"- Positions {result['positions']}. Executions {result['orders']}. HALT_NEW_ENTRIES {result['halted']}.",
             f"- 4H decision cycle {result['strategy_cycle']}.", ""]
    lines += [f"- {r['symbol']} warm-up contains {r['n']} closed 4H candles, latest close "
              f"{iso(r['last_open'] + FOUR_HOURS - 1)}." for r in warm]
    lines += [f"- {r['symbol']} latest closed 15m timestamp {iso(r['last_open'] + BAR_MS - 1)}." for r in newest]
    lines += [f"- {symbol} bookTicker bid {bid:.4f} and ask {ask:.4f}."
              for symbol, (bid, ask) in adapter.quotes.items()]
    lines += ["", "## Mainnet exchangeInfo overlay", "",
              "The read-only public snapshot was saved in SQLite and applied to this paper heartbeat.", ""]
    for row in specs:
        rules = json.loads(row["mainnet"])
        lines.append(f"- {row['symbol']} stepSize {rules['step']}, tickSize {rules['tick']}, "
                     f"MIN_NOTIONAL {rules['minimum']:g} USDT. Cache boundary {iso(row['mainnet_specs_at_utc'])}.")
    lines += ["", "The keyless test verifies public data, UTC scheduling, frozen hash checks and SQLite telemetry. "
              "A smoke heartbeat outside a 4H opening records telemetry without a historical rebalance. "
              "Credentialed exchange Demo fills and native stop endpoints require a separate account integration test."]
    atomic_bytes(Path(path), ("\n".join(lines) + "\n").encode("utf-8-sig"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--init", action="store_true")
    modes.add_argument("--once", action="store_true")
    modes.add_argument("--daemon", action="store_true")
    modes.add_argument("--clear-halt", action="store_true", help="Clear halt flags with an offline operator audit")
    parser.add_argument("--adapter", choices=("local-paper", "binance-demo", "bybit-demo"), default="local-paper")
    parser.add_argument("--capital", type=float, default=300)
    parser.add_argument("--db", type=Path, default=DB_DEFAULT)
    parser.add_argument("--smoke-report", type=Path)
    parser.add_argument("--reason", help="Required operator explanation for --clear-halt")
    parser.add_argument("--live-mainnet", action="store_true")
    parser.add_argument("--mainnet-spec-overlay", action=argparse.BooleanOptionalAction, default=True,
                        help="Apply public mainnet exchangeInfo to Binance Demo and local paper sizing (default on)")
    parser.add_argument("--catastrophe-drawdown-halt", "--catastrophe-drawdown", type=float,
                        help="Optional hard halt as a fraction of peak equity, at least 0.25")
    opts = parser.parse_args(argv)
    load_env(ROOT / ".env")
    if opts.live_mainnet:
        # Fail before creating even a Demo client if production was requested.
        import os
        if os.environ.get("I_UNDERSTAND_REAL_MONEY") != "YES":
            parser.error("Mainnet requires I_UNDERSTAND_REAL_MONEY=YES")
        parser.error("Phase 3 has no private production order routes")
    if opts.smoke_report and not (opts.once and opts.adapter == "local-paper" and opts.mainnet_spec_overlay):
        parser.error("--smoke-report requires --once with local-paper and the mainnet overlay")
    if opts.clear_halt:
        if not opts.reason or not opts.reason.strip():
            parser.error("--clear-halt requires a non-empty --reason")
        try:
            frozen = verify_frozen()
            if not opts.db.is_file():
                raise ValueError("The journal does not exist")
            with exclusive_runner(opts.db), closing(Journal(opts.db)) as journal:
                journal.clear_halt(now_ms(), opts.reason, frozen)
        except (ValueError, RuntimeError, OSError) as exc:
            parser.error(str(exc))
        print("Halt cleared and audited. Run demo-once and verify venue stops before restarting the daemon.")
        return 0
    if opts.reason is not None:
        parser.error("--reason is only supported with --clear-halt")
    verify_frozen()
    if opts.init:
        with exclusive_runner(opts.db), closing(Journal(opts.db)):
            print(f"Initialized {opts.db.resolve()}")
        return 0
    if opts.adapter == "binance-demo":
        adapter = BinanceFuturesDemoAdapter(mainnet_spec_overlay=opts.mainnet_spec_overlay)
    elif opts.adapter == "local-paper":
        adapter = LocalLivePaperAdapter(mainnet_spec_overlay=opts.mainnet_spec_overlay)
    else:
        adapter = BybitV5DemoAdapter()
    try:
        with exclusive_runner(opts.db), closing(Journal(opts.db)) as journal:
            runner = LiveRunner(journal, adapter, opts.capital, catastrophe_drawdown=opts.catastrophe_drawdown_halt)
            clock = CycleClock(adapter.feed)
            if opts.once:
                stamp = clock.now()
                result = runner.cycle(stamp)
                if opts.smoke_report:
                    if result["status"] != "ok":
                        raise RuntimeError("To verify a fresh smoke heartbeat use a new database or wait for the next UTC bar")
                    smoke(opts.smoke_report, runner, result, stamp)
                print(result, flush=True)
                return 0
            delay = 5
            while True:
                try:
                    stamp = clock.now()
                    sampled = time.monotonic()
                    result = runner.cycle(stamp)
                    if result["status"] == "ok":
                        print(result, flush=True)
                    delay = 5
                    following = boundary_for(stamp) + BAR_MS + BUFFER_MS
                    time.sleep(max(0.1, (following - stamp) / 1000 - (time.monotonic() - sampled)))
                except ValueError:
                    raise
                except Exception as failure:
                    print(f"Demo reconnect after {type(failure).__name__}; retry in {delay}s.", flush=True)
                    time.sleep(delay)
                    delay = min(60, delay * 2)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
