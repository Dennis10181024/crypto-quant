"""Explicit sealed-data capability and immutable test registration."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess

import pandas as pd

from .config import ROOT, SEALED_FROM, SealedDataError, utc

REGISTRATION = ROOT / "artifacts" / "oos" / "preregistered_protocol.md"
REGISTERED_SHA256 = "d8596d752f6f9db31d357ba6dcf0815013d764e549062b4979a1a80c5a8920b1"
FROZEN_FILES = {"src/crypto_quant/strategies/trend_strategies.py",
                "src/crypto_quant/trend_engine.py", "configs/phase1_snr.yaml"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class Registration:
    commit: str
    start: pd.Timestamp
    end: pd.Timestamp  # exclusive
    sha256: str

    @property
    def start_ms(self):
        return self.start.value // 1_000_000

    @property
    def end_ms(self):
        return self.end.value // 1_000_000

    def check(self, values):
        if len(values) and (utc(min(values)) < self.start or utc(max(values)) >= self.end):
            raise SealedDataError("Timestamp is outside the locked Phase 2 evaluation window")


def authorize(allowed, path=None, root=ROOT):
    if not allowed:
        raise SealedDataError("Pass --allow-sealed-oos to access the preregistered OOS window")
    path = REGISTRATION if path is None else Path(path)
    if not path.is_file():
        raise SealedDataError("Phase 2 preregistration is required before access")
    raw = path.read_bytes()
    envelope = re.search(r"~~~json\s*({.*?})\s*~~~", raw.decode("utf-8-sig"), re.S)
    if not envelope:
        raise SealedDataError("Invalid Phase 2 protocol envelope")
    record = json.loads(envelope.group(1))
    if record.get("schema") != 1 or record.get("primary") != "T2_Trend4H_LO":
        raise SealedDataError("Invalid Phase 2 protocol or primary strategy")
    if set(record.get("sha256", {})) != FROZEN_FILES:
        raise SealedDataError("Required frozen code hashes are missing")
    for name, expected in record["sha256"].items():
        if not (root / name).is_file() or digest((root / name).read_bytes()) != expected:
            raise SealedDataError(f"Frozen code hash mismatch for {name}")
    # Git may convert the preregistration's record to CRLF on checkout.
    protocol_hash = digest(raw.replace(b"\r\n", b"\n"))
    if protocol_hash != REGISTERED_SHA256:
        raise SealedDataError("The preregistered protocol has changed")
    start = utc(record["oos_start_utc"])
    last = pd.Timestamp(record["oos_last_day_utc"], tz="UTC")
    commit = record["phase15_commit"]
    if start != SEALED_FROM or last.year != 2026 or last.month != 12 or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise SealedDataError("Invalid locked dates or Phase 1.5 commit")
    if subprocess.run(["git", "merge-base", "--is-ancestor", commit, "main"], cwd=root,
                      capture_output=True).returncode:
        raise SealedDataError("The recorded Phase 1.5 commit must be in the local main branch")
    end = last + pd.Timedelta(days=1)
    if pd.Timestamp.now(tz="UTC").normalize() < end:
        raise SealedDataError("The locked OOS endpoint has not closed yet")
    return Registration(commit, start, end, protocol_hash)
