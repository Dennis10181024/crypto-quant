"""Read-only telemetry observer. Its only state mutation is the supervisor halt flag."""
import argparse
from contextlib import closing
from datetime import datetime
import json
import os
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from ..config import ROOT
from ..data_collector import atomic_bytes
from .environment import load_env
from .ledger_db import read_only
from .market import iso, now_ms

OUT = ROOT / "artifacts" / "demo" / "daily_status.md"
PARITY = ROOT / "artifacts" / "demo" / "parity_report.md"
DB = ROOT / "data" / "demo" / "demo_trading.db"


def last_resume(conn):
    row = conn.execute("SELECT ts_utc,rowid FROM audit WHERE category='operator_resume' ORDER BY ts_utc DESC,rowid DESC LIMIT 1").fetchone()
    return tuple(row) if row else None


def set_halt(path, reason, observed_resume=None):
    def authorizer(action, table, field, database, cause):
        if action == sqlite3.SQLITE_UPDATE:
            return (sqlite3.SQLITE_OK if table == "account_meta" and field in {"supervisor_halt", "supervisor_reason"}
                    else sqlite3.SQLITE_DENY)
        return sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_READ, sqlite3.SQLITE_SELECT,
                                               sqlite3.SQLITE_TRANSACTION) else sqlite3.SQLITE_DENY

    with closing(sqlite3.connect(path, timeout=15)) as conn, conn:
        conn.set_authorizer(authorizer)
        conn.execute("BEGIN IMMEDIATE")
        if last_resume(conn) != observed_resume:
            return None
        conn.execute("UPDATE account_meta SET supervisor_halt=1, supervisor_reason=CASE "
                     "WHEN supervisor_halt=1 AND supervisor_reason IS NOT NULL THEN supervisor_reason ELSE ? END "
                     "WHERE slot=1", (reason,))
        return conn.execute("SELECT supervisor_reason FROM account_meta WHERE slot=1").fetchone()[0]


def push(url, message):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in ("discord.com", "discordapp.com") or not parsed.path.startswith("/api/webhooks/"):
        raise ValueError("Discord webhook must be an HTTPS Discord API webhook")
    from urllib.request import HTTPRedirectHandler, build_opener

    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    data = json.dumps({"content": message[:1800], "allowed_mentions": {"parse": []}}).encode()
    request = Request(url, data=data, headers={
        "Content-Type": "application/json",
        "User-Agent": "DiscordBot (https://github.com/Dennis10181024/crypto-quant, 3.1c)",
    }, method="POST")
    with build_opener(NoRedirect).open(request, timeout=12) as response:
        response.read()


def supervise(path, parity=PARITY, out=OUT, *, now=None, notify=False):
    now = now_ms() if now is None else now
    lines, alerts = ["# Phase 3 Demo status", "", f"Snapshot UTC {iso(now)}."], []
    performance = []
    parity_state = "not run"
    with closing(read_only(path)) as conn:
        meta = conn.execute("SELECT * FROM account_meta").fetchone()
        observed_resume = last_resume(conn)
        if meta is None:
            lines += ["", "Journal initialized. Run the first Demo heartbeat to seed telemetry."]
        else:
            latest = conn.execute("SELECT * FROM equity_snapshots WHERE run_id=? ORDER BY ts_utc DESC LIMIT 1",
                                  (meta["run_id"],)).fetchone()
            average, = conn.execute("SELECT SUM(realized_slippage_bps * fill_price * filled_qty) / "
                                    "NULLIF(SUM(fill_price * filled_qty),0) FROM orders_and_fills "
                                    "WHERE run_id=? AND status IN ('filled','partial') AND ts_utc>=?",
                                    (meta["run_id"], now - 86_400_000)).fetchone()
            recent = conn.execute("SELECT detail FROM audit WHERE category='drawdown_alert' AND ts_utc>=? "
                                  "AND ts_utc<=? ORDER BY ts_utc DESC", (now - 86_400_000, now))
            performance.extend(dict.fromkeys(row[0] for row in recent))
            columns = {row["name"] for row in conn.execute("PRAGMA table_info(orders_and_fills)")}
            if "stop_slippage_bps" in columns:
                count, avg, worst = conn.execute("SELECT COUNT(stop_slippage_bps), AVG(stop_slippage_bps), "
                    "MAX(stop_slippage_bps) FROM orders_and_fills WHERE run_id=? AND ts_utc>=?",
                    (meta["run_id"], now - 86_400_000)).fetchone()
                if count:
                    lines += ["", f"- 24h stop fills {count}. Stop slippage mean {avg:.3f} bps, worst {worst:.3f} bps."]
            if meta["last_boundary"] is None or now - meta["last_boundary"] > 25 * 60_000:
                alerts.append("stale heartbeat over 25 minutes")
            if latest:
                for symbol in ("btc", "eth"):
                    if latest[f"{symbol}_qty"] > 0 and latest[f"active_{symbol}_stop"] is None:
                        alerts.append(f"{symbol.upper()} missing protective stop")
                peak = meta["peak_equity_usdt"]
                dd = 1 - latest["total_equity_usdt"] / peak if peak else 0.
                level = 20 if dd + 1e-12 >= .20 else 15 if dd + 1e-12 >= .15 else 0
                if level and not any(f"{level}%" in alert for alert in performance):
                    performance.append(f"Marked drawdown {dd:.3%} is above the {level}% alert level.")
                lines += ["", f"- Adapter {meta['adapter']}.",
                          f"- Latest equity {latest['total_equity_usdt']:.4f} USDT. Drawdown {dd:.3%}.",
                          f"- Gross leverage {latest['gross_leverage']:.6f}×.",
                          f"- BTC quantity {latest['btc_qty']:g}, stop {latest['active_btc_stop']}.",
                          f"- ETH quantity {latest['eth_qty']:g}, stop {latest['active_eth_stop']}."]
            if average is not None and average > 20:
                alerts.append(f"24h notional-weighted slippage over 20 bps ({average:.3f})")
            if parity.is_file():
                text = parity.read_text(encoding="utf-8-sig")
                if f"Run identity **{meta['run_id']}**" in text:
                    checked = next((line.removeprefix("Checked UTC ").rstrip(".") for line in text.splitlines()
                                    if line.startswith("Checked UTC ")), None)
                    try:
                        checked_ms = datetime.fromisoformat(checked).timestamp() * 1000 if checked else 0
                    except ValueError:
                        checked_ms = 0
                    if observed_resume and checked_ms <= observed_resume[0]:
                        parity_state = "rerun after operator resume"
                    else:
                        for value in ("PASS", "FAIL", "INSUFFICIENT"):
                            if f"Gate **{value}**." in text.splitlines():
                                parity_state = value
                                break
                else:
                    parity_state = "report belongs to another run"
            if parity_state == "FAIL":
                alerts.append("shadow parity mismatch")
            lines += [f"- 24h notional-weighted slippage {average if average is not None else 'no fills'} bps.",
                      f"- Parity {parity_state}."]
    if meta is not None:
        supervisor_reason = set_halt(path, ", ".join(alerts), observed_resume) if alerts else None
        if meta["halt_flag"]:
            lines.insert(4, f"- Runner halt_reason {meta['halt_reason'] or 'unrecorded'}")
        if meta["supervisor_halt"] or supervisor_reason:
            lines.insert(4, f"- Supervisor supervisor_reason {supervisor_reason or meta['supervisor_reason'] or 'unrecorded'}")
        lines.append(f"- Runner halt {bool(meta['halt_flag'])}. Supervisor halt {bool(meta['supervisor_halt'] or supervisor_reason)}.")
    lines += ["", "## Watchdog", "", *(["- RED · " + s for s in alerts] or ["- No critical anomaly observed."])]
    if performance:
        lines += ["", "## Performance alerts", "", *["- " + s for s in performance]]
    text = "\n".join(lines) + "\n"
    atomic_bytes(out, text.encode("utf-8-sig"))
    if notify and os.environ.get("DISCORD_WEBHOOK_URL"):
        halted = meta is not None and (meta["halt_flag"] or meta["supervisor_halt"])
        push(os.environ["DISCORD_WEBHOOK_URL"], ("🔴 " if alerts or halted else "🟠 " if performance else "") + text)
    return alerts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DB)
    parser.add_argument("--parity", type=Path, default=PARITY)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--notify", action="store_true", help="Explicitly deliver output if the Discord webhook is set")
    args = parser.parse_args(argv)
    load_env(ROOT / ".env")
    supervise(args.db, args.parity, args.out, notify=args.notify)
    print(args.out.resolve())


if __name__ == "__main__":
    main()
