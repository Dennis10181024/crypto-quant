"""Bounded Binance Vision archives and bounded, provenance-preserving FAPI fallback."""
import csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
from io import BytesIO, TextIOWrapper
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen
from uuid import uuid4
from zipfile import ZipFile

import pandas as pd

from .config import BAR_MS, DEV_START_UTC, FUND_MS, ROOT, SYMBOLS, guard_range, guard_timestamps

DEV_CUTOFF_UTC = "2024-12-31T23:59:59Z"
VISION = "https://data.binance.vision/data/futures/um"
FAPI = "https://fapi.binance.com/fapi/v1"
OHLCV = ["open", "high", "low", "close", "volume"]
KLINE = ["open_ms", *OHLCV, "close_ms"]
FUNDING = ["source_ms", "interval_hours", "funding_rate"]
STEPS = {"15m": BAR_MS, "1h": BAR_MS * 4, "4h": BAR_MS * 16}


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def atomic_bytes(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        temporary.write_bytes(blob)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_url(url):
    for attempt in range(4):
        try:
            with urlopen(url, timeout=25) as response:
                return response.read()
        except HTTPError as error:
            if error.code == 404:
                return None
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
        except (TimeoutError, URLError):
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)


def epoch_ms(ts):
    return ts.value // 1_000_000


@dataclass(frozen=True)
class Archive:
    symbol: str
    kind: str
    interval: str
    period: str

    def info(self):
        if self.symbol not in SYMBOLS or self.kind not in ("klines", "fundingRate", "markPriceKlines"):
            raise ValueError("Unsupported archive")
        if self.kind != "fundingRate" and self.interval not in STEPS:
            raise ValueError("Unsupported interval")
        if len(self.period) not in (7, 10):
            raise ValueError("Specify a UTC month or day")
        daily = len(self.period) == 10
        start = pd.Timestamp(self.period, tz="UTC")
        end = start + (pd.Timedelta(days=1) if daily else pd.offsets.MonthBegin())
        guard_range(start, end - pd.Timedelta(milliseconds=1))
        interval_dir = "" if self.kind == "fundingRate" else f"/{self.interval}"
        filename_kind = self.kind if self.kind == "fundingRate" else self.interval
        period_type = "daily" if daily else "monthly"
        relative = f"{period_type}/{self.kind}/{self.symbol}{interval_dir}/{self.symbol}-{filename_kind}-{self.period}.zip"
        return relative, VISION + "/" + relative


def parse_archive(blob, kind):
    with ZipFile(BytesIO(blob)) as archive:
        names = archive.namelist()
        if len(names) != 1 or not names[0].endswith(".csv"):
            raise ValueError("Expected a single Binance CSV")
        with archive.open(names[0]) as handle:
            rows = csv.reader(TextIOWrapper(handle, encoding="utf-8-sig"))
            return parse_rows(rows, kind)


def parse_rows(rows, kind):
    funding = kind == "fundingRate"
    records = []
    for index, row in enumerate(rows):
        if index == 0 and row[0] in {"open_time", "openTime", "calc_time"}:
            continue
        if funding:
            records.append((int(row[0]), int(row[1]), float(row[2])))
        else:
            records.append((int(row[0]), *(float(value) for value in row[1:6]), int(row[6])))
    frame = pd.DataFrame(records, columns=FUNDING if funding else KLINE)
    check_frame(frame, kind)
    return frame


def check_frame(frame, kind):
    for field in (("source_ms",) if kind == "fundingRate" else ("open_ms", "close_ms")):
        guard_timestamps(frame[field])


def archive_data(archive, raw):
    relative, url = archive.info()
    path = raw / relative
    provenance = path.with_suffix(".json")
    if path.exists() and provenance.exists():
        record = json.loads(provenance.read_text(encoding="utf-8"))
        blob = path.read_bytes()
        frame = parse_archive(blob, archive.kind)
        if sha256(blob) != record["sha256"]:
            raise ValueError(f"Cache hash mismatch: {path}")
        return frame, record
    blob = read_url(url)
    if blob is None:
        return None, None
    frame = parse_archive(blob, archive.kind)
    digest = sha256(blob)
    checksum_blob = read_url(url + ".CHECKSUM")
    expected = checksum_blob.decode().split()[0].lower() if checksum_blob else None
    if expected is not None and digest != expected:
        raise ValueError(f"Binance checksum mismatch: {url}")
    record = {"path": relative, "url": url, "sha256": digest, "exchange_checksum": expected, "rows": len(frame)}
    atomic_bytes(path, blob)
    atomic_bytes(provenance, json.dumps(record, sort_keys=True).encode())
    return frame, record


def rest_page(symbol, kind, interval, start, end, raw):
    guard_range(start, end)
    if symbol not in SYMBOLS or kind not in ("klines", "markPriceKlines", "fundingRate"):
        raise ValueError("Unsupported request")
    params = {"symbol": symbol, "startTime": start, "endTime": end, "limit": 1000}
    if kind != "fundingRate":
        params["interval"] = interval
    url = FAPI + "/" + kind + "?" + urlencode(params)
    relative = f"rest/{kind}/{symbol}/{start}_{end}_{interval}.json"
    path = raw / relative
    tag = path.with_suffix(".sha256")
    cached = path.exists() and tag.exists()
    blob = path.read_bytes() if cached else read_url(url)
    if blob is None:
        raise ValueError(f"Missing FAPI response: {url}")
    decoded = json.loads(blob)
    if not isinstance(decoded, list):
        raise ValueError(f"Unexpected FAPI response: {url}")
    if kind == "fundingRate":
        decoded = [(row["fundingTime"], 8, row["fundingRate"]) for row in decoded]
    frame = parse_rows(decoded, kind)
    key = "source_ms" if kind == "fundingRate" else "open_ms"
    if len(frame) and (frame[key].min() < start or frame[key].max() > end):
        raise ValueError(f"FAPI returned rows outside the requested window: {url}")
    digest = sha256(blob)
    if cached and digest != tag.read_text(encoding="ascii"):
        raise ValueError(f"Invalid FAPI cache hash: {url}")
    if not cached:
        atomic_bytes(path, blob)
        atomic_bytes(tag, digest.encode("ascii"))
    return frame, {"path": relative, "url": url, "sha256": digest, "exchange_checksum": None, "rows": len(frame)}


def align_funding(frame):
    check_frame(frame, "fundingRate")
    source = frame["source_ms"].astype("int64")
    aligned = source // FUND_MS * FUND_MS
    if ((source - aligned) > 60_000).any() or (frame["interval_hours"] != 8).any():
        raise ValueError("Funding records must be 8-hour settlements within 60 s after the grid")
    return frame.assign(settlement_ms=aligned)


def expected_grid(step):
    start, cutoff = guard_range(DEV_START_UTC, DEV_CUTOFF_UTC)
    return pd.Index(range(epoch_ms(start), epoch_ms(cutoff) + 1, step))


def contiguous_ranges(values, step):
    if not len(values):
        return
    first = previous = int(values[0])
    for item in values[1:]:
        item = int(item)
        if item != previous + step:
            yield first, previous
            first = item
        previous = item
    yield first, previous


def _collect_series(symbol, kind, archives, raw, manifest):
    funding = kind == "fundingRate"
    step = FUND_MS if funding else BAR_MS
    key = "settlement_ms" if funding else "open_ms"
    columns = [*FUNDING, key] if funding else KLINE
    frames = [frames for frames, _ in archives if frames is not None]
    if frames:
        frame = pd.concat(frames, ignore_index=True)
        if funding:
            frame = align_funding(frame)
    else:
        frame = pd.DataFrame(columns=columns)
    if frame[key].duplicated().any():
        raise ValueError(f"Duplicate Binance monthly records: {symbol} {kind}")
    expected = expected_grid(step)
    missing = expected.difference(frame[key])
    if not funding and len(missing):
        days = pd.to_datetime(missing, unit="ms", utc=True).strftime("%Y-%m-%d").unique()
        for day in days:
            partition, record = archive_data(Archive(symbol, kind, "15m", day), raw)
            if record is not None:
                manifest.append(record)
                frame = pd.concat([frame, partition[partition[key].isin(missing)]], ignore_index=True)
                missing = expected.difference(frame[key])
    hard_end = epoch_ms(pd.Timestamp(DEV_CUTOFF_UTC))
    rest_additions = []
    for lo, hi in contiguous_ranges(missing, step):
        for left in range(lo, hi + 1, step * 1000):
            right = min(left + step * 999, hi)
            request_end = min(right + (60_000 if funding else 0), hard_end)
            page, record = rest_page(symbol, kind, "" if funding else "15m", left, request_end, raw)
            manifest.append(record)
            if funding:
                page = align_funding(page)
            accepted = page[page[key].isin(missing)]
            if len(accepted):
                rest_additions.append(accepted)
    if rest_additions:
        frame = pd.concat([frame, *rest_additions], ignore_index=True)
    if frame[key].duplicated().any():
        raise ValueError(f"Duplicate Binance records after fallback: {symbol} {kind}")
    return frame.sort_values(key, ignore_index=True)


def collect(raw: Path = ROOT / "data" / "raw"):
    months = pd.date_range(DEV_START_UTC, DEV_CUTOFF_UTC, freq="MS")
    tasks = [Archive(symbol, kind, "15m", month.strftime("%Y-%m"))
             for symbol in SYMBOLS for kind in ("klines", "markPriceKlines", "fundingRate") for month in months]
    tasks += [Archive(symbol, "klines", interval, month.strftime("%Y-%m"))
              for symbol in SYMBOLS for interval in ("1h", "4h") for month in months if month.month in (1, 7)]
    partitions = {}
    with ThreadPoolExecutor(max_workers=10) as pool:
        for index, (task, result) in enumerate(zip(tasks, pool.map(lambda task: archive_data(task, raw), tasks)), 1):
            partitions[task] = result
            if index % 60 == 0:
                print(f"Checked {index}/{len(tasks)} Binance archives", flush=True)
    manifest = [record for _, record in partitions.values() if record is not None]
    for symbol in SYMBOLS:
        for kind in ("klines", "markPriceKlines", "fundingRate"):
            selected = [result for task, result in partitions.items()
                        if task.symbol == symbol and task.kind == kind and task.interval == "15m"]
            frame = _collect_series(symbol, kind, selected, raw, manifest)
            check_frame(frame, kind)
            path = raw / "assembled" / f"{symbol}_{kind}.parquet"
            buffer = BytesIO()
            frame.to_parquet(buffer, index=False)
            blob = buffer.getvalue()
            atomic_bytes(path, blob)
            manifest.append({"path": path.relative_to(raw).as_posix(), "url": None, "sha256": sha256(blob),
                             "exchange_checksum": None, "rows": len(frame)})
            print(f"Assembled {symbol} {kind}: {len(frame):,} rows", flush=True)
    atomic_bytes(raw / "sha256_manifest.json", json.dumps(manifest, indent=2, sort_keys=True).encode())
