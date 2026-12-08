"""SQLite journal and in-process locking for one execution writer per account."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

SCHEMA = """
CREATE TABLE IF NOT EXISTS account_meta (
 slot INTEGER PRIMARY KEY CHECK(slot=1), run_id TEXT UNIQUE NOT NULL, adapter TEXT NOT NULL,
 initial_capital_usdt REAL NOT NULL, frozen_code_sha256 TEXT NOT NULL, started_utc INTEGER NOT NULL,
 peak_equity_usdt REAL NOT NULL, halt_flag INTEGER NOT NULL DEFAULT 0, halt_reason TEXT,
 supervisor_halt INTEGER NOT NULL DEFAULT 0, supervisor_reason TEXT,
 last_boundary INTEGER, api_errors INTEGER NOT NULL DEFAULT 0, phase TEXT NOT NULL DEFAULT 'ready',
 state_json TEXT NOT NULL DEFAULT '{}', warmup_start INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS signal_snapshots (
 run_id TEXT NOT NULL, timestamp_4h_utc INTEGER NOT NULL, symbol TEXT NOT NULL,
 score_S REAL, vol_ann REAL, atr24 REAL, fr_72h_ann REAL, raw_target_w REAL, capped_target_w REAL,
 cooldown_active INTEGER NOT NULL, action_reason TEXT NOT NULL,
 PRIMARY KEY(run_id, timestamp_4h_utc, symbol));
CREATE TABLE IF NOT EXISTS orders_and_fills (
 run_id TEXT NOT NULL, order_id TEXT, client_order_id TEXT NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL,
 order_type TEXT NOT NULL, requested_qty REAL NOT NULL, filled_qty REAL NOT NULL,
 ref_open_price REAL, fill_price REAL, realized_slippage_bps REAL, fee_usdt REAL, status TEXT NOT NULL,
 ts_utc INTEGER NOT NULL, reason TEXT NOT NULL, protective INTEGER NOT NULL, venue_ts_utc INTEGER,
 PRIMARY KEY(run_id, client_order_id, status));
CREATE TABLE IF NOT EXISTS funding_events (
 run_id TEXT NOT NULL, settlement_utc INTEGER NOT NULL, symbol TEXT NOT NULL,
 mark_price REAL NOT NULL, position_qty REAL NOT NULL, funding_rate REAL NOT NULL, cashflow_usdt REAL NOT NULL,
 PRIMARY KEY(run_id, settlement_utc, symbol));
CREATE TABLE IF NOT EXISTS equity_snapshots (
 run_id TEXT NOT NULL, ts_utc INTEGER NOT NULL, cash_usdt REAL NOT NULL, unrealized_pnl REAL NOT NULL,
 total_equity_usdt REAL NOT NULL, gross_leverage REAL NOT NULL, btc_qty REAL NOT NULL, eth_qty REAL NOT NULL,
 active_btc_stop REAL, active_eth_stop REAL, PRIMARY KEY(run_id, ts_utc));
CREATE TABLE IF NOT EXISTS candles (
 interval TEXT NOT NULL, symbol TEXT NOT NULL, open_ms INTEGER NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(interval, symbol, open_ms));
CREATE TABLE IF NOT EXISTS funding_source (
 symbol TEXT NOT NULL, source_ms INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(symbol,source_ms));
CREATE TABLE IF NOT EXISTS audit (
 ts_utc INTEGER NOT NULL, category TEXT NOT NULL, detail TEXT NOT NULL, PRIMARY KEY(ts_utc, category, detail));
CREATE TRIGGER IF NOT EXISTS immutable_operator_resume_update BEFORE UPDATE ON audit
 WHEN OLD.category = 'operator_resume' OR NEW.category = 'operator_resume'
 BEGIN SELECT RAISE(ABORT, 'operator_resume audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS immutable_operator_resume_delete BEFORE DELETE ON audit
 WHEN OLD.category = 'operator_resume'
 BEGIN SELECT RAISE(ABORT, 'operator_resume audit is append-only'); END;
CREATE TRIGGER IF NOT EXISTS immutable_operator_resume_replace BEFORE INSERT ON audit
 WHEN NEW.category = 'operator_resume' AND EXISTS (
  SELECT 1 FROM audit WHERE ts_utc=NEW.ts_utc AND category=NEW.category AND detail=NEW.detail)
 BEGIN SELECT RAISE(ABORT, 'operator_resume audit is append-only'); END;
CREATE TABLE IF NOT EXISTS execution_specs (
 ts_utc INTEGER NOT NULL, symbol TEXT NOT NULL, native TEXT NOT NULL, mainnet TEXT, bid REAL, ask REAL,
 PRIMARY KEY(ts_utc, symbol));
CREATE TABLE IF NOT EXISTS warmup_segments (
 start_utc INTEGER PRIMARY KEY, anchor_utc INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS decision_quantities (
 run_id TEXT NOT NULL, timestamp_4h_utc INTEGER NOT NULL, symbol TEXT NOT NULL,
 continuous_target_qty REAL, venue_legal_qty REAL NOT NULL, actual_filled_qty REAL NOT NULL,
 mainnet_would_reject INTEGER NOT NULL, actual_position_qty REAL NOT NULL,
 PRIMARY KEY(run_id, timestamp_4h_utc, symbol));
CREATE TABLE IF NOT EXISTS decision_state (
 run_id TEXT NOT NULL, timestamp_4h_utc INTEGER NOT NULL, payload TEXT NOT NULL,
 PRIMARY KEY(run_id, timestamp_4h_utc));
"""

ORDER_TELEMETRY = {
    "continuous_target_qty": "REAL", "venue_legal_qty": "REAL", "actual_filled_qty": "REAL",
    "mainnet_would_reject": "INTEGER", "reduce_only": "INTEGER", "stop_trigger_price": "REAL",
    "trigger_time_utc": "INTEGER", "actual_fill_price": "REAL", "stop_slippage_bps": "REAL",
    "trigger_time_source": "TEXT", "notional_reference_price": "REAL",
    "mainnet_rejection_reason": "TEXT",
    "pre_order_equity_usdt": "REAL", "pre_order_pos_qty": "REAL", "sizing_mark_price": "REAL",
    "execution_phase": "TEXT",
}


def has_table(conn, name):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def warmup_segments(conn, meta):
    anchor = meta["warmup_start_utc"] if "warmup_start_utc" in meta.keys() else meta["warmup_start"]
    initial = (meta["started_utc"], anchor)
    return [initial, *map(tuple, conn.execute("SELECT start_utc,anchor_utc FROM warmup_segments ORDER BY start_utc"))] if (
        has_table(conn, "warmup_segments")) else [initial]


def read_only(path):
    connection = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA query_only=ON")
    return connection


@contextmanager
def exclusive_runner(path):
    """An OS lock is released on process exit, including after a crash."""
    lock = Path(path).with_suffix(".runner.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as handle:
        if not handle.tell():
            handle.write(b"1")
            handle.flush()
        handle.seek(0)
        if __import__("os").name == "nt":
            import msvcrt
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("This database already has an execution writer") from exc
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise RuntimeError("This database already has an execution writer") from exc
            try:
                yield
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)


class Journal:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, isolation_level=None, timeout=15)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        with self.atomic():
            self.add_columns("orders_and_fills", ORDER_TELEMETRY)
            self.add_columns("decision_quantities", {"mainnet_rejection_reason": "TEXT"})
            self.add_columns("execution_specs", {"mainnet_specs_at_utc": "INTEGER"})
            self.add_columns("account_meta", {"warmup_start_utc": "INTEGER"})
            self.db.execute("UPDATE account_meta SET warmup_start_utc=warmup_start WHERE warmup_start_utc IS NULL")

    def add_columns(self, table, definitions):
        columns = {row["name"] for row in self.db.execute(f"PRAGMA table_info({table})")}
        for name, storage in definitions.items():
            if name not in columns:
                self.db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {storage}")

    def close(self):
        self.db.close()

    @contextmanager
    def atomic(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.db.rollback()
            raise
        else:
            self.db.commit()

    def meta(self):
        return self.db.execute("SELECT * FROM account_meta WHERE slot=1").fetchone()

    def create(self, adapter, capital, code_hash, start, warmup):
        self.db.execute("INSERT OR IGNORE INTO account_meta("
                        "slot,run_id,adapter,initial_capital_usdt,frozen_code_sha256,started_utc,peak_equity_usdt,"
                        "warmup_start,warmup_start_utc) VALUES(1,?,?,?,?,?,?,?,?)",
                        (uuid4().hex, adapter, capital, code_hash, start, capital, warmup, warmup))
        row = self.meta()
        if (row["adapter"], row["initial_capital_usdt"], row["frozen_code_sha256"]) != (adapter, capital, code_hash):
            raise ValueError("Adapter, starting capital or frozen code differs from the recorded run")
        return row

    def row(self, table, fields):
        names = ", ".join(fields)
        placeholders = ", ".join("?" for _ in fields)
        self.db.execute(f"INSERT OR IGNORE INTO {table} ({names}) VALUES ({placeholders})", tuple(fields.values()))

    def audit(self, ts, category, detail):
        self.row("audit", {"ts_utc": ts, "category": category, "detail": detail})

    def halt(self, ts, reason):
        self.db.execute("UPDATE account_meta SET halt_flag=1, halt_reason=COALESCE(halt_reason, ?) WHERE slot=1",
                        (reason,))
        self.audit(ts, "HALT_NEW_ENTRIES", reason)

    def clear_halt(self, ts, reason, frozen_hash):
        reason = reason.strip()
        if not reason:
            raise ValueError("An operator explanation is required to clear a halt")
        with self.atomic():
            account = self.meta()
            if account is None or account["frozen_code_sha256"] != frozen_hash:
                raise ValueError("Journal has no account matching the verified frozen strategy")
            if json.loads(account["state_json"]).get("pending_buy") is not None:
                raise ValueError("Cannot clear halt while pending_buy is unresolved")
            details = {"resume_id": uuid4().hex, "reason": reason, "run_id": account["run_id"],
                       "prior_halt_reason": account["halt_reason"], "prior_supervisor_reason": account["supervisor_reason"],
                       "prior_halt_flag": account["halt_flag"], "prior_supervisor_halt": account["supervisor_halt"],
                       "prior_api_errors": account["api_errors"], "prior_phase": account["phase"]}
            self.db.execute("INSERT INTO audit VALUES (?, 'operator_resume', ?)", (ts, json.dumps(details, ensure_ascii=False)))
            self.db.execute("UPDATE account_meta SET halt_flag=0, halt_reason=NULL, supervisor_halt=0, "
                            "supervisor_reason=NULL, api_errors=0, phase='ready' WHERE slot=1")

    def retire_legacy_drawdown_halt(self, ts):
        meta = self.meta()
        if meta["halt_reason"] == "15% marked drawdown" and not self.db.execute(
                "SELECT 1 FROM audit WHERE category='HALT_NEW_ENTRIES' AND detail<>'15% marked drawdown' LIMIT 1").fetchone():
            self.db.execute("UPDATE account_meta SET halt_flag=0, halt_reason=NULL WHERE slot=1")
            self.audit(ts, "migration", "Retired Phase 3 drawdown-only runner halt")
        if meta["supervisor_reason"] == "marked drawdown at or above 15%":
            self.db.execute("UPDATE account_meta SET supervisor_halt=0, supervisor_reason=NULL WHERE slot=1")
            self.audit(ts, "migration", "Retired Phase 3 drawdown-only supervisor halt")

    def peak(self, equity):
        self.db.execute("UPDATE account_meta SET peak_equity_usdt=MAX(peak_equity_usdt, ?) WHERE slot=1", (equity,))
        return self.meta()["peak_equity_usdt"]

    def error(self, ts, reason):
        self.db.execute("UPDATE account_meta SET api_errors=api_errors+1 WHERE slot=1")
        self.audit(ts, "api_error", reason)
        row = self.meta()
        if row is not None and row["api_errors"] >= 3:
            self.halt(ts, "three consecutive API errors")

    def state(self, ts, data):
        self.db.execute("UPDATE account_meta SET last_boundary=?, state_json=?, phase='ready', api_errors=0 WHERE slot=1",
                        (ts, json.dumps(data, ensure_ascii=False, allow_nan=False)))

    def count_orders(self, run, ts):
        midnight = ts // 86_400_000 * 86_400_000
        count, = self.db.execute("SELECT COUNT(DISTINCT client_order_id) FROM orders_and_fills "
                                 "WHERE run_id=? AND protective=0 AND ts_utc>=? AND ts_utc<? "
                                 "AND status IN ('intent','filled','partial','submitted')",
                                 (run, midnight, midnight + 86_400_000)).fetchone()
        return count
