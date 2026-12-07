"""Validate the sealed UTC grid and build closed-bar inputs from official data."""
from io import BytesIO
import json

import numpy as np
import pandas as pd

from .config import BAR_MS, DEV_START_UTC, FUND_MS, ROOT, SYMBOLS, guard_range, guard_timestamps
from .data_collector import (
    KLINE, OHLCV, STEPS, atomic_bytes, contiguous_ranges, expected_grid, parse_archive, sha256,
)

DEV_CUTOFF_UTC = "2024-12-31T23:59:59Z"

# Independent 15m and 1h archives agree on these volumes. The native 4h
# archive alone disagrees; require these exact observations if encountered.
NATIVE_4H_VOLUME = {
    "BTCUSDT": (62207.626, 62235.670),
    "ETHUSDT": (860777.704, 860899.086),
}


def _guard_data(frame):
    for field in ("open_ms", "close_ms", "source_ms", "settlement_ms"):
        if field in frame:
            guard_timestamps(frame[field])


def load_frame(path, start=DEV_START_UTC, end=DEV_CUTOFF_UTC):
    """Validate the whole payload before applying a requested row slice."""
    lo, hi = guard_range(start, end)
    frame = pd.read_parquet(path)
    _guard_data(frame)
    time = "open_ms" if "open_ms" in frame else "settlement_ms"
    if start == DEV_START_UTC and end == DEV_CUTOFF_UTC:
        return frame
    return frame[frame[time].between(lo.value // 1_000_000, hi.value // 1_000_000)].reset_index(drop=True)


def _validate_klines(frame, interval):
    _guard_data(frame)
    opens = frame.open_ms
    step = STEPS[interval]
    if not opens.is_monotonic_increasing or opens.duplicated().any():
        raise ValueError(f"Unsorted or duplicate {interval} opens")
    if not (opens.mod(step).eq(0) & frame.close_ms.eq(opens + step - 1)).all():
        raise ValueError(f"Invalid {interval} open/close timestamps")
    valid = (np.isfinite(frame[OHLCV]).all(axis=1)
             & frame.low.gt(0) & frame.volume.ge(0)
             & frame.low.le(frame[["open", "close"]].min(axis=1))
             & frame.high.ge(frame[["open", "close"]].max(axis=1)))
    if not valid.all():
        raise ValueError(f"Invalid {interval} OHLCV")


def align_bars(raw, mark):
    _validate_klines(raw, "15m")
    _validate_klines(mark, "15m")
    grid = pd.Index(expected_grid(BAR_MS), dtype="int64", name="open_ms")
    x = raw.set_index("open_ms").reindex(grid)
    for field in ["open", "high", "low", "close"]:
        x[f"mark_{field}"] = mark.set_index("open_ms")[field].reindex(grid)
    x["close_ms"] = grid + BAR_MS - 1
    x["available"] = x.open.notna() & x.mark_open.notna()
    return x.reset_index()


def resample(bars, interval):
    """Label by UTC open and expose aggregates only through the actual close timestamp."""
    step = STEPS[interval]
    grouped = bars.groupby(bars.open_ms // step * step, sort=True)
    agg = grouped.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                      close=("close", "last"), volume=("volume", "sum"), count=("open", "count"))
    complete = agg.pop("count") == step // BAR_MS
    agg.loc[~complete, OHLCV] = np.nan
    agg["close_ms"] = agg.index + step - 1
    agg["available"] = complete
    _guard_data(agg.reset_index())
    return agg.reset_index()


def _write_frame(path, frame):
    _guard_data(frame)
    buffer = BytesIO()
    frame.to_parquet(buffer, index=False)
    blob = buffer.getvalue()
    atomic_bytes(path, blob)
    return sha256(blob)


def _validate_funding(funding):
    expected = expected_grid(FUND_MS)
    actual = pd.Index(funding.settlement_ms)
    _guard_data(funding)
    if actual.duplicated().any() or not actual.is_monotonic_increasing:
        raise ValueError("Unsorted or duplicate funding settlements")
    if (not np.isfinite(funding.funding_rate).all() or not funding.interval_hours.eq(8).all()
            or not (funding.source_ms - funding.settlement_ms).between(0, 60_000).all()):
        raise ValueError("Malformed funding rates or settlement alignment")
    if len(actual.difference(expected)):
        raise ValueError("Unexpected funding settlement times")
    return len(expected), len(expected.difference(actual))


def _utc_ms(instant):
    return pd.Timestamp(instant, unit="ms", tz="UTC").isoformat()


def prepare(raw=ROOT / "data" / "raw", output=ROOT / "data" / "processed",
            report=ROOT / "artifacts" / "verification" / "data_quality.md"):
    guard_range(DEV_START_UTC, DEV_CUTOFF_UTC)
    manifest_path = raw / "sha256_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for source in manifest:
        if sha256((raw / source["path"]).read_bytes()) != source["sha256"]:
            raise ValueError(f"Source hash mismatch: {source['path']}")
    audit = ["# Binance USDⓈ-M development data quality", "",
             "UTC window **2020-01-01 through 2024-12-31**, inclusive. The Dev loader validates every open, close, "
             "funding event and exchange source timestamp before returning records.", "",
             "| Symbol | 15m expected | Trade 15m actual | Mark 15m actual | Tradable 15m | 1H complete | 4H complete | Funding actual / expected | Funding alignment |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    gaps = []
    spot_checks = []
    results = {}
    errors = []
    for symbol in SYMBOLS:
        base = raw / "assembled"
        trade = load_frame(base / f"{symbol}_klines.parquet")
        mark = load_frame(base / f"{symbol}_markPriceKlines.parquet")
        funding = load_frame(base / f"{symbol}_fundingRate.parquet")
        bars = align_bars(trade, mark)
        expected, missing = _validate_funding(funding)
        funding_aligned = 100 * (expected - missing) / expected
        funding_offsets = funding.source_ms - funding.settlement_ms
        gaps.append(f"- {symbol} funding timestamp offsets: {funding_offsets.ne(0).sum():,} rounded to their "
                    f"scheduled 8-hour boundary, maximum source delay {funding_offsets.max()} ms. "
                    f"Missing funding settlements: {missing}.")
        if missing:
            errors.append(f"{symbol}: {missing} missing funding settlements")
        results.update({
            f"{symbol}_15m.parquet": _write_frame(output / f"{symbol}_15m.parquet", bars),
            f"{symbol}_funding.parquet": _write_frame(output / f"{symbol}_funding.parquet", funding),
        })
        for field, label in (("open", "trade"), ("mark_open", "mark")):
            missing_grid = bars.loc[bars[field].isna(), "open_ms"].to_numpy()
            if not len(missing_grid):
                gaps.append(f"- {symbol} {label} 15m: zero gaps.")
            for start, end in contiguous_ranges(missing_grid, BAR_MS):
                gaps.append(f"- {symbol} {label} 15m: {_utc_ms(start)} through {_utc_ms(end)} "
                            f"({(end-start)//BAR_MS + 1:,} missing opens).")
        complete_counts = []
        for interval in ("1h", "4h"):
            derived = resample(bars, interval)
            complete_counts.append(int(derived.available.sum()))
            results[f"{symbol}_{interval}.parquet"] = _write_frame(output / f"{symbol}_{interval}.parquet", derived)
            selected = [source for source in manifest if f"/klines/{symbol}/{interval}/" in source["path"]]
            reference = pd.concat([parse_archive((raw / source["path"]).read_bytes(), "klines")
                                   for source in selected], ignore_index=True)
            _validate_klines(reference, interval)
            match = derived[derived.available].merge(reference[KLINE], on="open_ms", suffixes=("", "_binance"))
            failures = 0
            documented = 0
            for column in [*OHLCV, "close_ms"]:
                unequal = ~np.isclose(match[column], match[f"{column}_binance"], rtol=1e-10, atol=1e-8)
                if interval == "4h" and column == "volume":
                    actual, native = NATIVE_4H_VOLUME[symbol]
                    observed = (match.open_ms.eq(1657944000000) & np.isclose(match.volume, actual, rtol=0, atol=1e-8)
                                & np.isclose(match.volume_binance, native, rtol=0, atol=1e-8))
                    documented = int((unequal & observed).sum())
                    if documented:
                        spot_checks.append(f"- {symbol} native 4h volume exception at 2022-07-16 04:00 UTC. "
                                           f"15m rollup {actual:.3f}, native 4h {native:.3f}; native 1h agrees with "
                                           "the 15m buckets for this interval. The engine uses the exact 15m rollup.")
                    unequal &= ~observed
                failures += int(unequal.sum())
            reference_absent = sum(len(derived[(derived.open_ms >= group.open_ms.min())
                                               & (derived.open_ms <= group.open_ms.max())
                                               & derived.available & ~derived.open_ms.isin(group.open_ms)])
                                   for _, group in reference.groupby(
                                       pd.to_datetime(reference.open_ms, unit="ms", utc=True).dt.strftime("%Y-%m")))
            if failures or reference_absent or len(selected) != 10:
                errors.append(f"{symbol} {interval}: {failures} value mismatches and {reference_absent} missing reference bars")
            spot_checks.append(f"- {symbol} {interval}: {len(selected)} January/July archive months, "
                               f"{len(match):,} complete matched bars of {len(reference):,} exchange rows. "
                               f"{failures:,} unexplained differences, {documented} documented volume differences "
                               f"and {reference_absent:,} missing reference bars. "
                               f"{len(reference)-len(match):,} reference bars overlapped incomplete 15m buckets.")
        audit.append(f"| {symbol} | {len(bars):,} | {len(trade):,} | {len(mark):,} | {bars.available.sum():,} | "
                     f"{complete_counts[0]:,} | {complete_counts[1]:,} | {len(funding):,} / {expected:,} | {funding_aligned:.3f}% |")
    audit += ["", "## Coverage and gaps", "",
              "Every absent interval remains untradable and retains null OHLCV. Higher-timeframe buckets require all "
              "constituent trade bars. Missing candles in all queried official sources establish unavailable historical "
              "coverage. The archive and REST responses alone do not establish the cause of an outage.", "", *gaps,
              "", "## Independent 1H / 4H reconciliation", "",
              "Open, high, low, close, base volume and close timestamp were checked against native Binance futures "
              "intervals. UTC buckets close at the final constituent 15m close, with OHLCV available after that close.",
              "", *spot_checks, "", "## SHA-256 provenance", "",
              f"Raw manifest SHA-256: {sha256(manifest_path.read_bytes())}. All {len(manifest):,} listed payloads "
              f"were rehashed, including {sum(bool(row['exchange_checksum']) for row in manifest):,} with official sidecars.",
              "", "| Processed file | SHA-256 |", "|---|---|"]
    audit += [f"| {name} | {digest} |" for name, digest in results.items()]
    audit += ["", "<details><summary>Verified raw archives and fallback responses</summary>", "",
              "| Cache path | Rows | SHA-256 | Binance sidecar |", "|---|---:|---|---|"]
    audit += [f"| {row['path']} | {row['rows']} | {row['sha256']} | {'verified' if row['exchange_checksum'] else '—'} |"
              for row in manifest]
    audit += ["", "</details>", "", "## Verification status", "", *errors] if errors else [
        "", "</details>", "", "**Verification passed** subject to the untradable intervals listed above."]
    atomic_bytes(report, ("\n".join(audit) + "\n").encode("utf-8-sig"))
    if errors:
        raise ValueError("Data verification failed. See data_quality.md")
    atomic_bytes(output / "input_sha256.json", json.dumps(results, sort_keys=True, indent=2).encode())


def load_market(output=ROOT / "data" / "processed"):
    hashes = json.loads((output / "input_sha256.json").read_text(encoding="utf-8"))
    market = {}
    for symbol in SYMBOLS:
        market[symbol] = {}
        for kind in ("15m", "1h", "4h", "funding"):
            name = f"{symbol}_{kind}.parquet"
            blob = (output / name).read_bytes()
            frame = load_frame(BytesIO(blob))
            if sha256(blob) != hashes[name]:
                raise ValueError(f"Processed input hash mismatch: {name}")
            market[symbol][kind] = frame
    return market
