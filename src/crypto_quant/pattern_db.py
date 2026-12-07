"""Write one reproducible point-in-time feature row and conditional outcome per setup."""
from contextlib import closing
from dataclasses import replace
from io import BytesIO
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

import numpy as np
import pandas as pd

from .config import BAR_MS
from .data_collector import atomic_bytes, sha256
from .engine import E1, EXITS, Tape, simulate
from .strategy_snr import SEQUENCE_FIELDS

OUTCOME_FIELDS = (
    "filled", "exit_reason", "fill_time_utc", "exit_time_utc", "exit_phase", "net_pnl_usdt", "net_r_multiple",
    "gross_r_multiple", "funding_pnl", "fee_slippage_cost", "mae_r", "mfe_r", "holding_bars",
    "is_win_net", "entry_notional", "maker_fees", "taker_fees", "slippage_cost", "insurance_credit",
)


def _time(value):
    return pd.Timestamp(value, unit="ms", tz="UTC") if value is not None else pd.NaT


def _outcome(row, signal_ms):
    values = {name: row.get(name) for name in OUTCOME_FIELDS}
    values["fill_time_utc"] = _time(row.get("fill_ms"))
    exit_ms = row.get("exit_ms")
    if exit_ms is not None and row.get("exit_phase") == "close":
        exit_ms += BAR_MS - 1
    values["exit_time_utc"] = _time(exit_ms)
    if row["filled"] and row["fill_ms"] <= signal_ms:
        raise AssertionError("Pattern outcome filled before signal was observable")
    return values


def independent_outcomes(tape, setup, config):
    """Replay a single signal on its own 1,000 USDT account with identical E1–E3 entries."""
    start = setup.signal_idx
    end = start + 1 + config.order_wait + max(config.hold_e1, config.hold_e2, config.hold_e3)
    view = tape.window(start, end, setup.symbol)
    return simulate(view, [replace(setup, signal_idx=0)], config)


def export(groups, tape: Tape, replay, config, output: Path):
    records = []
    ids = []
    sequences = []
    for group in groups:
        for setup, feature, sequence in zip(group.setups, group.features, group.sequences, strict=True):
            results = independent_outcomes(tape, setup, config)
            row = dict(feature)
            for variant in EXITS:
                outcome = _outcome(results[variant].outcomes[setup.setup_id], setup.signal_ms)
                if variant == E1:
                    row.update({key: outcome[key] for key in ("filled", "fill_time_utc", "exit_time_utc", "exit_reason", "exit_phase")})
                row.update({f"{variant[:2].lower()}_{key}": value for key, value in outcome.items()})
            actual = replay.outcomes.get(setup.setup_id, {"filled": False, "exit_reason": "macro_filter"})
            row["portfolio_e1_filled"] = actual["filled"]
            row["portfolio_e1_exit_reason"] = actual["exit_reason"]
            records.append(row)
            ids.append(setup.setup_id)
            sequences.append(sequence)
    frame = pd.DataFrame(records)
    if not len(frame):
        raise ValueError("No candidate records to export")
    frame = frame.sort_values(["signal_time_utc", "symbol", "setup_id"], ignore_index=True)
    if frame.setup_id.duplicated().any():
        raise ValueError("Duplicate setup identifier")
    order = pd.Index(ids).get_indexer(frame.setup_id)
    tensor = np.stack(sequences)[order]
    if tensor.shape != (len(frame), 30, 8) or not np.isfinite(tensor).all():
        raise ValueError("Invalid pre-signal tensor")

    parquet = BytesIO()
    frame.to_parquet(parquet, index=False)
    arrays = BytesIO()
    # Dense arrays stay efficient for PyTorch loading. setup_id is the row key, with pickle disabled.
    np.savez_compressed(arrays, setup_id=frame.setup_id.to_numpy(dtype=str), sequence=tensor,
                        fields=np.asarray(SEQUENCE_FIELDS))
    output.mkdir(parents=True, exist_ok=True)
    target = output / "snr_pattern_db.sqlite"
    temporary = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
    try:
        sql_frame = frame.copy()
        for column in [name for name in frame if name.endswith("_utc")]:
            sql_frame[column] = frame[column].map(lambda ts: ts.isoformat() if pd.notna(ts) else None)
        integers = {name: "Int64" for name in sql_frame
                    if name == "filled" or name.endswith(("_filled", "_is_win_net", "_holding_bars"))
                    or pd.api.types.is_bool_dtype(sql_frame[name])}
        sql_frame = sql_frame.astype(integers)
        with closing(sqlite3.connect(temporary)) as conn, conn:
            sql_frame.to_sql("setups", conn, index=False)
            conn.execute("CREATE UNIQUE INDEX setups_id ON setups(setup_id)")
            conn.execute("CREATE INDEX setups_time ON setups(signal_time_utc)")
            conn.execute("CREATE INDEX setups_symbol_side ON setups(symbol, side)")
            if conn.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("SQLite pattern integrity check failed")
            stored = pd.read_sql_query("SELECT * FROM setups ORDER BY signal_time_utc, symbol, setup_id", conn)
            pd.testing.assert_frame_equal(sql_frame, stored.astype(integers), check_dtype=False, check_exact=True)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    parquet_path = output / "snr_pattern_db.parquet"
    tensor_path = output / "snr_pattern_sequences.npz"
    atomic_bytes(parquet_path, parquet.getvalue())
    atomic_bytes(tensor_path, arrays.getvalue())
    with np.load(tensor_path, allow_pickle=False) as saved:
        if not np.array_equal(saved["setup_id"], pd.read_parquet(parquet_path).setup_id):
            raise ValueError("Pattern file keys differ")
    checksums = {path.name: sha256(path.read_bytes()) for path in (parquet_path, target, tensor_path)}
    atomic_bytes(output / "pattern_sha256.json", (json.dumps(checksums, indent=2) + "\n").encode())
    return frame, checksums
