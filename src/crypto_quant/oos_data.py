"""Bounded and verified Binance Phase 2 input collection."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass
from io import BytesIO, TextIOWrapper
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from zipfile import ZipFile

import numpy as np
import pandas as pd

from .config import BAR_MS, FUND_MS, ROOT, SYMBOLS
from .data_collector import OHLCV, atomic_bytes, contiguous_ranges, read_url
from .oos_protocol import authorize, digest

VISION = "https://data.binance.vision/data"
FAPI = "https://fapi.binance.com/fapi/v1"
SPOT_REST = ("https://api.binance.com/api/v3", "https://data-api.binance.vision/api/v3")
RAW = ROOT / "data" / "raw_oos"
PROCESSED = ROOT / "data" / "processed_oos"
ARTIFACTS = ROOT / "artifacts" / "oos"
DAY = 96 * BAR_MS
INTERVALS = {"15m": BAR_MS, "1h": 4 * BAR_MS, "4h": 16 * BAR_MS}
KINDS = ("klines", "markPriceKlines", "fundingRate", "spot")
FIELDS = ["open_ms", *OHLCV, "close_ms"]
FUND_FIELDS = ["source_ms", "interval_hours", "funding_rate"]


def milliseconds(value):
    raw = int(value)
    return raw // 1000 if raw >= 10 ** 15 else raw


def read_rows(rows, kind, lock):
    records = []
    funding = kind == "fundingRate"
    for row in rows:
        if row[0] in ("open_time", "openTime", "calc_time"):
            continue
        if funding:
            records.append((milliseconds(row[0]), int(row[1]), float(row[2])))
        else:
            records.append((milliseconds(row[0]), *(float(item) for item in row[1:6]), milliseconds(row[6])))
    data = pd.DataFrame(records, columns=FUND_FIELDS if funding else FIELDS)
    for field in ("source_ms",) if funding else ("open_ms", "close_ms"):
        lock.check(data[field])
    return data


@dataclass(frozen=True)
class Period:
    kind: str
    symbol: str
    interval: str
    start: pd.Timestamp
    stop: pd.Timestamp
    cadence: str

    def resource(self, lock):
        lock.check([self.start, self.stop - pd.Timedelta(milliseconds=1)])
        if self.kind not in KINDS or self.symbol not in SYMBOLS or self.interval not in INTERVALS:
            raise ValueError("Unexpected Binance data series")
        directory = "spot" if self.kind == "spot" else "futures/um"
        folder = "klines" if self.kind == "spot" else self.kind
        funding = self.kind == "fundingRate"
        label = self.start.strftime("%Y-%m" if self.cadence == "monthly" else "%Y-%m-%d")
        series = self.kind if funding else self.interval
        interval_part = "" if funding else f"/{self.interval}"
        return f"{directory}/{self.cadence}/{folder}/{self.symbol}{interval_part}/{self.symbol}-{series}-{label}.zip"


def cached(path):
    tag = path.with_suffix(path.suffix + ".json")
    if path.is_file() and tag.is_file():
        blob = path.read_bytes()
        record = json.loads(tag.read_text(encoding="utf-8"))
        if record["sha256"] != digest(blob):
            raise ValueError(f"OOS raw cache hash mismatch: {path.name}")
        return blob, record
    return None, None


def record_payload(path, raw, blob, url, size, expected=None):
    result = {"path": path.relative_to(raw).as_posix(), "url": url, "sha256": digest(blob),
              "official_sha256": expected, "rows": size}
    if expected and result["sha256"] != expected:
        raise ValueError(f"Binance archive checksum mismatch: {url}")
    atomic_bytes(path, blob)
    atomic_bytes(path.with_suffix(path.suffix + ".json"), json.dumps(result, sort_keys=True).encode())
    return result


def archive(period, lock, raw):
    relative = period.resource(lock)
    path = raw / relative
    blob, record = cached(path)
    url = VISION + "/" + relative
    if blob is None:
        blob = read_url(url)
        if blob is None:
            return None, {"url": url, "unavailable": "HTTP 404", "rows": 0}
    with ZipFile(BytesIO(blob)) as z:
        members = [n for n in z.namelist() if n.endswith(".csv")]
        if len(members) != 1:
            raise ValueError(f"Unexpected Binance ZIP layout: {url}")
        with z.open(members[0]) as handle:
            data = read_rows(csv.reader(TextIOWrapper(handle, encoding="utf-8-sig")), period.kind, lock)
    if record is None:
        checksum = read_url(url + ".CHECKSUM")
        expected = checksum.decode().split()[0].lower() if checksum else None
        record = record_payload(path, raw, blob, url, len(data), expected)
    return data, record


def rest(kind, symbol, interval, start, end, lock, raw):
    lock.check([start, end])
    if start > end or kind not in KINDS or symbol not in SYMBOLS or interval not in INTERVALS:
        raise ValueError("Invalid bounded Binance request")
    name = "klines" if kind == "spot" else kind
    query = {"symbol": symbol, "startTime": start, "endTime": end, "limit": 1000}
    if kind != "fundingRate":
        query["interval"] = interval
    relative = f"rest/{kind}/{symbol}/{interval}/{start}_{end}.json"
    path = raw / relative
    blob, record = cached(path)
    if blob is None:
        for base in SPOT_REST if kind == "spot" else (FAPI,):
            url = base + "/" + name + "?" + urlencode(query)
            try:
                blob = read_url(url)
                if blob is not None:
                    break
            except HTTPError as error:
                if kind != "spot" or base == SPOT_REST[-1] or error.code not in (403, 451):
                    raise
        if blob is None:
            raise ValueError(f"Binance REST endpoint unavailable: {url}")
    body = json.loads(blob)
    if not isinstance(body, list):
        raise ValueError(f"Binance REST returned a non-array for {relative}")
    if kind == "fundingRate":
        body = [(item["fundingTime"], 8, item["fundingRate"]) for item in body]
    data = read_rows(body, kind, lock)
    key = "source_ms" if kind == "fundingRate" else "open_ms"
    if len(data) and not data[key].between(start, end).all():
        raise ValueError(f"Binance REST returned data outside its query: {relative}")
    if record is None:
        record = record_payload(path, raw, blob, url, len(data))
    return data, record


def align_funding(data):
    aligned = data.source_ms.astype("int64") // FUND_MS * FUND_MS
    if (not data.interval_hours.eq(8).all() or not (data.source_ms - aligned).between(0, 60_000).all()
            or not np.isfinite(data.funding_rate.astype(float)).all()):
        raise ValueError("Unexpected funding schedule or invalid funding values")
    return data.assign(settlement_ms=aligned)


def validate_candles(frame, interval):
    stride = INTERVALS[interval]
    if frame.open_ms.duplicated().any() or not frame.open_ms.is_monotonic_increasing:
        raise ValueError(f"Duplicate or unsorted {interval} candles")
    if (not frame.open_ms.mod(stride).eq(0).all() or not frame.close_ms.eq(frame.open_ms + stride - 1).all()
            or not np.isfinite(frame[OHLCV].to_numpy(dtype=float)).all()
            or not (frame.low.gt(0) & frame.low.le(frame[["open", "close"]].min(axis=1))
                    & frame.high.ge(frame[["open", "close"]].max(axis=1)) & frame.volume.ge(0)).all()):
        raise ValueError(f"Bad Binance {interval} timestamp or OHLCV")


def grid_for(lock, step):
    return pd.RangeIndex(lock.start_ms, lock.end_ms, step)


def rollup(bars, interval):
    step = INTERVALS[interval]
    groups = bars.groupby(bars.open_ms // step * step, sort=True)
    rows = groups.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                      close=("close", "last"), volume=("volume", "sum"), count=("open", "count"))
    rows["available"] = rows.pop("count").eq(step // BAR_MS)
    rows.loc[~rows.available, OHLCV] = np.nan
    rows["close_ms"] = rows.index + step - 1
    return rows.reset_index()


def series(kind, symbol, parts, lock, raw, manifest):
    funding = kind == "fundingRate"
    step = FUND_MS if funding else BAR_MS
    key = "settlement_ms" if funding else "open_ms"
    frames = [item for item in parts if item is not None and len(item)]
    frame = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=FUND_FIELDS if funding else FIELDS)
    if funding:
        frame = align_funding(frame)
    if frame[key].duplicated().any():
        raise ValueError(f"Duplicate archive observations for {symbol} {kind}")
    expected = grid_for(lock, step)
    missing = expected.difference(frame[key])
    if len(missing) and not funding:
        attempted = {r["url"] for r in manifest}
        for day in pd.to_datetime(missing, unit="ms", utc=True).normalize().unique():
            period = Period(kind, symbol, "15m", day, day + pd.Timedelta(days=1), "daily")
            if VISION + "/" + period.resource(lock) in attempted:
                continue
            extra, record = archive(period, lock, raw)
            manifest.append(record)
            if extra is not None and not extra.empty:
                frame = pd.concat([frame, extra[extra[key].isin(missing)]], ignore_index=True)
        missing = expected.difference(frame[key])
    supplements = []
    for lo, hi in contiguous_ranges(missing, step):
        for first in range(lo, hi + 1, step * 1000):
            latest = min(hi, first + step * 999)
            last = min(latest + (60_000 if funding else step - 1), lock.end_ms - 1)
            extra, record = rest(kind, symbol, "15m", first, last, lock, raw)
            manifest.append(record)
            if len(extra):
                if funding:
                    extra = align_funding(extra)
                supplements.append(extra[extra[key].isin(missing)])
    if supplements:
        frame = pd.concat([frame, *supplements], ignore_index=True)
    frame = frame.sort_values(key, ignore_index=True)
    if frame[key].duplicated().any() or len(pd.Index(frame[key]).difference(expected)):
        raise ValueError(f"Invalid archive or fallback dates for {symbol} {kind}")
    if not funding:
        validate_candles(frame, "15m")
    return frame


def assemble(trade, marks, lock):
    grid = grid_for(lock, BAR_MS)
    bars = trade.set_index("open_ms").reindex(grid)
    mark = marks.set_index("open_ms").reindex(grid)
    for key in ("open", "high", "low", "close"):
        bars[f"mark_{key}"] = mark[key]
    bars["close_ms"] = grid + BAR_MS - 1
    bars["available"] = bars.open.notna() & mark.open.notna()
    return bars.rename_axis("open_ms").reset_index()


def label_ms(ms):
    return pd.Timestamp(ms, unit="ms", tz="UTC").isoformat()


def report_gaps(symbol, label, grid, found, step):
    missing = grid.difference(found)
    if not len(missing):
        return [f"- {symbol} {label}: zero gaps."]
    return [f"- {symbol} {label}: {label_ms(lo)} through {label_ms(hi)} inclusive, "
            f"{(hi-lo)//step + 1} omitted intervals after archive and REST reconciliation."
            for lo, hi in contiguous_ranges(missing, step)]


def write_parquet(path, frame):
    buffer = BytesIO()
    frame.to_parquet(buffer, index=False)
    data = buffer.getvalue()
    atomic_bytes(path, data)
    return digest(data)


def compare(rebuilt, reference, symbol, interval, errors, notes, period):
    validate_candles(reference, interval)
    merged = rebuilt[rebuilt.available].merge(reference, on="open_ms", suffixes=("", "_native"))
    price_count = sum(int((~np.isclose(merged[name], merged[name + "_native"], rtol=1e-10, atol=1e-8)).sum())
                      for name in ("open", "high", "low", "close"))
    date_count = int(merged.close_ms.ne(merged.close_ms_native).sum())
    reference_gaps = int((rebuilt.available & ~rebuilt.open_ms.isin(reference.open_ms)).sum())
    discrepancies = merged[~np.isclose(merged.volume, merged.volume_native, rtol=1e-10, atol=1e-8)]
    if price_count or date_count or reference_gaps or not len(merged):
        errors.append(f"{symbol} {interval} {period}: {price_count} price and {date_count} time mismatches, "
                      f"{reference_gaps} missing native reference bars.")
    notes.append(f"- {symbol} {interval} {period}: {len(merged):,} common complete bars "
                 f"out of {len(reference):,} native rows, {price_count} price differences, "
                 f"{date_count} time differences, {len(discrepancies)} volume differences.")
    for row in discrepancies.itertuples(index=False):
        notes.append(f"  - {label_ms(row.open_ms)}: 15m rollup {row.volume:.8f}, native {row.volume_native:.8f} base units.")


def collect(lock, raw=RAW, output=PROCESSED, report=ARTIFACTS / "oos_data_quality.md"):
    manifest = []
    sizes, gaps, notes, errors = [], [], [], []
    hashes = {}
    months = pd.date_range(lock.start, lock.end, freq="MS", inclusive="left")
    complete = [month for month in months if month + pd.offsets.MonthBegin() <= lock.end]
    tail = pd.date_range(complete[-1] + pd.offsets.MonthBegin(), lock.end, freq="D", inclusive="left")
    tasks = [Period(kind, symbol, "15m", month, month + pd.offsets.MonthBegin(), "monthly")
             for symbol in SYMBOLS for kind in KINDS for month in complete]
    tasks += [Period(kind, symbol, "15m", day, day + pd.Timedelta(days=1), "daily")
              for symbol in SYMBOLS for kind in KINDS if kind != "fundingRate" for day in tail]
    native = [Period("klines", symbol, interval, month, month + pd.offsets.MonthBegin(), "monthly")
              for symbol in SYMBOLS for interval in ("1h", "4h") for month in complete if month.month in (1, 7)]
    partitions = {}
    try:
        queries = tasks + native
        with ThreadPoolExecutor(max_workers=10) as pool:
            for i, (task, (data, record)) in enumerate(zip(
                    queries, pool.map(lambda x: archive(x, lock, raw), queries), strict=True), 1):
                partitions[task] = data
                manifest.append(record)
                if i % 50 == 0 or i == len(queries):
                    print(f"Checked {i}/{len(queries)} locked Binance archive paths", flush=True)
        for symbol in SYMBOLS:
            by_kind = {kind: series(kind, symbol, (value for key, value in partitions.items()
                       if key.kind == kind and key.symbol == symbol and key.interval == "15m"), lock, raw, manifest)
                       for kind in KINDS}
            trade, mark, funding, spot = (by_kind[k] for k in KINDS)
            expected = grid_for(lock, BAR_MS)
            schedule = grid_for(lock, FUND_MS)
            bars = assemble(trade, mark, lock)
            spot_bars = assemble(spot, spot, lock)
            for frame, label in ((trade, "trade 15m"), (mark, "mark 15m"), (spot, "spot 15m")):
                gaps.extend(report_gaps(symbol, label, expected, frame.open_ms, BAR_MS))
                if len(pd.Index(expected // DAY).unique().difference(frame.open_ms // DAY)):
                    errors.append(f"{symbol} {label}: at least one entire day absent from the official sources.")
                if expected[0] not in frame.open_ms.values or expected[-1] not in frame.open_ms.values:
                    errors.append(f"{symbol} {label}: first or last required 15m candle is missing.")
            gaps.extend(report_gaps(symbol, "funding", schedule, funding.settlement_ms, FUND_MS))
            if len(funding) != len(schedule):
                errors.append(f"{symbol}: {len(schedule) - len(funding)} missing funding settlements.")
            source_offset = funding.source_ms - funding.settlement_ms
            gaps.append(f"- {symbol}: {source_offset.ne(0).sum():,} source clock offsets mapped to their scheduled "
                        f"boundary. Maximum offset {source_offset.max()} ms.")
            frames = {"15m": bars, "funding": funding, "spot_15m": spot_bars}
            for interval in ("1h", "4h"):
                derived = rollup(bars, interval)
                frames[interval] = derived
                for task in (x for x in native if x.symbol == symbol and x.interval == interval):
                    reference = partitions[task]
                    label = task.start.strftime("%Y-%m")
                    local = derived[derived.open_ms.between(task.start.value // 1_000_000,
                                     task.stop.value // 1_000_000 - 1)]
                    if reference is None:
                        errors.append(f"{symbol} {interval}: independent archive {label} unavailable.")
                        continue
                    compare(local, reference, symbol, interval, errors, notes, label)
                first = tail[0].value // 1_000_000
                reference, record = rest("klines", symbol, interval, first, lock.end_ms - 1, lock, raw)
                manifest.append(record)
                compare(derived[derived.open_ms >= first], reference, symbol, interval, errors, notes,
                        "December bounded REST")
            sizes.append(f"| {symbol} | {len(expected):,} | {len(trade):,} | {len(mark):,} | "
                         f"{bars.available.sum():,} | {len(spot):,} | {frames['1h'].available.sum():,} | "
                         f"{frames['4h'].available.sum():,} | {len(funding):,} / {len(schedule):,} | {len(funding)/len(schedule):.3%} |")
            for name, frame in frames.items():
                path = output / f"{symbol}_{name}.parquet"
                hashes[path.name] = write_parquet(path, frame)
            print(f"Reconciled OOS input coverage for {symbol}", flush=True)
    except Exception as exc:
        errors.append(f"Acquisition or validation stopped with {type(exc).__name__}: {exc}")
    raw_manifest = json.dumps({"protocol_sha256": lock.sha256, "sources": manifest}, indent=2, ensure_ascii=False).encode()
    raw_manifest_hash = digest(raw_manifest)
    atomic_bytes(raw / "sha256_manifest.json", raw_manifest)
    lines = ["# Binance Phase 2 OOS data audit", "",
             f"Locked UTC interval {lock.start.isoformat()} inclusive to {lock.end.isoformat()} exclusive.",
             f"Preregistration SHA-256 {lock.sha256}.", "",
             f"**{'FAIL: coverage could not be verified' if errors else 'PASS: verified locked-window coverage'}**",
             "", *[f"- {error}" for error in errors], "", "## Coverage", "",
             "| Symbol | 15m expected | Futures trade | Futures mark | Tradable | Actual spot | 1H complete | 4H complete | Funding count | Funding alignment |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|", *sizes,
             "", "## Gaps and UTC funding", "", *gaps, "",
             "Missing observations retain null values and cannot trade. Archive and REST absence establishes "
             "the coverage gap. The exchange cause remains unknown from these inputs.", "",
             "## Native timeframe reconciliation", "", *notes, "",
             "Higher-timeframe rollups use the exact 15m inputs. Native base-volume disagreements remain documented "
             "with each value. Price or timestamp disagreements fail the audit.", "",
             "## SHA-256 provenance", "",
             f"Raw manifest SHA-256 {raw_manifest_hash}. {sum(bool(r.get('official_sha256')) for r in manifest)} payloads "
             "matched published Binance sidecars. The bounded REST payloads have separately recorded local hashes.", "",
             "| Processed input | SHA-256 |", "|---|---|",
             *[f"| {path} | {value} |" for path, value in hashes.items()], "",
             "<details><summary>Raw payloads and archive availability</summary>", "",
             "| Source | Rows | Local SHA-256 | Official sidecar / availability |", "|---|---:|---|---|"]
    lines += [f"| {r.get('path', r['url'])} | {r['rows']} | {r.get('sha256', '—')} | "
              f"{r.get('official_sha256') or r.get('unavailable', '—')} |" for r in manifest]
    lines += ["", "</details>"]
    atomic_bytes(report, ("\n".join(lines) + "\n").encode("utf-8-sig"))
    if errors:
        raise ValueError("OOS input verification is incomplete. See oos_data_quality.md.")
    inputs = {"protocol_sha256": lock.sha256, "start_ms": lock.start_ms, "end_ms": lock.end_ms,
              "files": hashes, "raw_manifest_sha256": raw_manifest_hash, "audit_sha256": digest(report.read_bytes())}
    atomic_bytes(output / "input_sha256.json", json.dumps(inputs, indent=2, sort_keys=True).encode())


def load_verified(lock, output=PROCESSED, report=ARTIFACTS / "oos_data_quality.md"):
    manifest_bytes = (output / "input_sha256.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    if (manifest["protocol_sha256"], manifest["start_ms"], manifest["end_ms"]) != (lock.sha256, lock.start_ms, lock.end_ms):
        raise ValueError("OOS inputs do not match the locked registration")
    if digest(report.read_bytes()) != manifest["audit_sha256"]:
        raise ValueError("OOS data quality artifact has changed")
    market = {}
    for symbol in SYMBOLS:
        market[symbol] = {}
        for kind in ("15m", "1h", "4h", "funding", "spot_15m"):
            path = f"{symbol}_{kind}.parquet"
            blob = (output / path).read_bytes()
            if digest(blob) != manifest["files"][path]:
                raise ValueError(f"Processed OOS SHA-256 mismatch: {path}")
            frame = pd.read_parquet(BytesIO(blob))
            for column in ("open_ms", "close_ms", "source_ms", "settlement_ms"):
                if column in frame:
                    lock.check(frame[column])
            market[symbol][kind] = frame
    return market, digest(manifest_bytes)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--allow-sealed-oos", action="store_true")
    args = parser.parse_args(argv)
    lock = authorize(args.allow_sealed_oos)
    if (ARTIFACTS / "one_shot_receipt.json").exists():
        raise ValueError("The one-shot attempt already exists. Input acquisition is frozen.")
    collect(lock)


if __name__ == "__main__":
    main()
