"""Demo execution CLI. Local paper mode uses public market data without API keys."""
import argparse
from contextlib import closing
from pathlib import Path
import time

from .config import BAR_MS, ROOT
from .data_collector import atomic_bytes
from .execution.adapters import BinanceFuturesDemoAdapter, BybitV5DemoAdapter, LocalLivePaperAdapter
from .execution.environment import load_env
from .execution.ledger_db import Journal, exclusive_runner
from .execution.live_runner import DB_DEFAULT, LiveRunner, verify_frozen
from .execution.market import BUFFER_MS, FOUR_HOURS, iso, now_ms


def smoke(path, runner, result, observed_now):
    adapter = runner.adapter
    if adapter.name != "local-paper":
        raise ValueError("Public live-feed smoke reports apply to local-paper only")
    warm = runner.journal.db.execute("SELECT symbol, COUNT(*) AS n, MAX(open_ms) AS last_open FROM candles "
                                     "WHERE interval='4h' GROUP BY symbol").fetchall()
    newest = runner.journal.db.execute("SELECT symbol, MAX(open_ms) AS last_open FROM candles "
                                       "WHERE interval='15m' GROUP BY symbol").fetchall()
    lines = ["# Phase 3 Binance live-feed smoke", "",
             f"**PASS** at {iso(observed_now)} UTC using public Binance USDⓈ-M data and the local paper adapter.", "",
             f"- Heartbeat boundary {iso(result['boundary'])}.",
             f"- Frozen strategy SHA-256 {runner.code_hash}.",
             f"- Initial capital {runner.capital:.2f} USDT. Observed paper equity {result['equity']:.4f} USDT.",
             f"- Positions {result['positions']}. Executions {result['orders']}. HALT_NEW_ENTRIES {result['halted']}.",
             f"- 4H decision cycle {result['strategy_cycle']}.", ""]
    lines += [f"- {r['symbol']} warm-up contains {r['n']} closed 4H candles, latest close "
              f"{iso(r['last_open'] + FOUR_HOURS - 1)}." for r in warm]
    lines += [f"- {r['symbol']} latest closed 15m timestamp {iso(r['last_open'] + BAR_MS - 1)}." for r in newest]
    lines += [f"- {symbol} bookTicker bid {bid:.4f} and ask {ask:.4f}."
              for symbol, (bid, ask) in adapter.quotes.items()]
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
    parser.add_argument("--adapter", choices=("local-paper", "binance-demo", "bybit-demo"), default="local-paper")
    parser.add_argument("--capital", type=float, default=300)
    parser.add_argument("--db", type=Path, default=DB_DEFAULT)
    parser.add_argument("--smoke-report", type=Path)
    parser.add_argument("--live-mainnet", action="store_true")
    parser.add_argument("--mainnet-spec-overlay", action=argparse.BooleanOptionalAction, default=True,
                        help="Apply public mainnet exchangeInfo to Binance Demo sizing (default on)")
    parser.add_argument("--catastrophe-drawdown", type=float,
                        help="Optional hard halt as a fraction of peak equity, at least 0.25")
    opts = parser.parse_args(argv)
    load_env(ROOT / ".env")
    if opts.live_mainnet:
        # Fail before creating even a Demo client if production was requested.
        import os
        if os.environ.get("I_UNDERSTAND_REAL_MONEY") != "YES":
            parser.error("Mainnet requires I_UNDERSTAND_REAL_MONEY=YES")
        parser.error("Phase 3 has no private production order routes")
    if opts.smoke_report and not (opts.once and opts.adapter == "local-paper"):
        parser.error("--smoke-report requires --once with local-paper")
    verify_frozen()
    if opts.init:
        with exclusive_runner(opts.db), closing(Journal(opts.db)):
            print(f"Initialized {opts.db.resolve()}")
        return 0
    if opts.adapter == "binance-demo":
        adapter = BinanceFuturesDemoAdapter(mainnet_spec_overlay=opts.mainnet_spec_overlay)
    else:
        adapter = {"local-paper": LocalLivePaperAdapter, "bybit-demo": BybitV5DemoAdapter}[opts.adapter]()
    try:
        with exclusive_runner(opts.db), closing(Journal(opts.db)) as journal:
            runner = LiveRunner(journal, adapter, opts.capital, catastrophe_drawdown=opts.catastrophe_drawdown)
            if opts.once:
                stamp = now_ms()
                result = runner.cycle(stamp)
                if opts.smoke_report:
                    if result["status"] != "ok":
                        raise RuntimeError("To verify a fresh smoke heartbeat use a new database or wait for the next UTC bar")
                    smoke(opts.smoke_report, runner, result, stamp)
                print(result, flush=True)
                return 0
            delay = 5
            while True:
                stamp = now_ms()
                try:
                    result = runner.cycle(stamp)
                    if result["status"] == "ok":
                        print(result, flush=True)
                    delay = 5
                    current = now_ms()
                    following = (current - BUFFER_MS) // BAR_MS * BAR_MS + BAR_MS + BUFFER_MS
                    time.sleep(max(0.1, (following - current) / 1000))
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
