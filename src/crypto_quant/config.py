from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

DEV_START_UTC = "2020-01-01T00:00:00Z"
DEV_CUTOFF_UTC = "2024-12-31T23:59:59Z"
SEALED_FROM = pd.Timestamp("2025-01-01T00:00:00Z")
START = pd.Timestamp(DEV_START_UTC)
BAR_MS = 900_000
FUND_MS = 8 * 60 * 60 * 1000
SYMBOLS = ("BTCUSDT", "ETHUSDT")
ROOT = Path(__file__).resolve().parents[2]


class SealedDataError(ValueError):
    """A requested or observed timestamp is in the sealed period."""


def utc(value):
    if isinstance(value, (str, pd.Timestamp)):
        ts = pd.Timestamp(value)
        if ts.tzinfo is None:
            raise ValueError("Timestamp requires an explicit timezone")
        return ts.tz_convert("UTC")
    return pd.Timestamp(int(value), unit="ms", tz="UTC")


def guard_range(start, end):
    start, end = utc(start), utc(end)
    if start >= SEALED_FROM or end >= SEALED_FROM:
        raise SealedDataError("Development data ends before 2025-01-01T00:00:00Z")
    if start < START or start > end:
        raise ValueError(f"Expected {DEV_START_UTC} <= start <= end")
    return start, end


def guard_timestamps(values):
    if len(values):
        guard_range(min(values), max(values))


@dataclass(frozen=True)
class Settings:
    symbols: tuple[str, ...]
    dev_cutoff_utc: str
    capital: float
    pilot_capital: float
    maker_fee: float
    taker_fee: float
    limit_through: float
    stop_slippage: float
    risk_fraction: float
    gross_cap: float
    min_notional: float
    maintenance_margin: float
    pivot_15m: int
    pivot_1h: int
    atr_length: int
    impulse_atr: float
    zone_half_atr: float
    breakout_atr: float
    retracement_max: float
    outer_atr: float
    min_stop: float
    max_stop: float
    min_rr: float
    order_wait: int
    hold_e1: int
    hold_e2: int
    hold_e3: int
    be_buffer: float
    trail_atr: float
    funding_long_max: float
    funding_short_min: float
    random_seeds: int
    bootstrap_draws: int
    bootstrap_days: int

    def __post_init__(self):
        if self.dev_cutoff_utc != DEV_CUTOFF_UTC or self.symbols != SYMBOLS:
            raise ValueError("Phase 1 cutoff and symbols are fixed")
        if not 0 < self.gross_cap <= 1 or self.min_notional < 10:
            raise ValueError("Invalid gross cap or minimum notional")
        if self.limit_through < 0.0002:
            raise ValueError("Limit orders require at least 2 bps penetration")


def load_settings(path=ROOT / "configs" / "phase1_snr.yaml"):
    values = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    values["symbols"] = tuple(values["symbols"])
    return Settings(**values)
