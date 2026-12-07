from io import BytesIO
from zipfile import ZipFile

import pandas as pd
import pytest

from crypto_quant import cli, data_collector
from crypto_quant.config import SEALED_FROM, SealedDataError
from crypto_quant.data_collector import Archive, archive_data, rest_page
from crypto_quant.data_quality import load_frame

SEALED_MS = SEALED_FROM.value // 1_000_000


@pytest.mark.parametrize("kind", ["klines", "markPriceKlines", "fundingRate"])
@pytest.mark.parametrize("period", ["2025-01", "2025-01-01"])
def test_download_sealed_before_network(tmp_path, monkeypatch, kind, period):
    monkeypatch.setattr(data_collector, "read_url", lambda _: pytest.fail("unexpected network"))
    with pytest.raises(SealedDataError):
        archive_data(Archive("BTCUSDT", kind, "15m", period), tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("field", ["open_ms", "close_ms", "source_ms", "settlement_ms"])
def test_loader_checks_whole_payload_even_when_request_is_earlier(tmp_path, field):
    path = tmp_path / "bad.parquet"
    pd.DataFrame({field: [SEALED_MS]}).to_parquet(path)
    with pytest.raises(SealedDataError):
        load_frame(path, "2024-12-31T00:00:00Z", "2024-12-31T23:59:59Z")


def test_cli_and_loader_fail_sealed_range_before_io(tmp_path):
    with pytest.raises(SealedDataError):
        cli.main(["collect", "--end", "2025-01-01T08:00:00+08:00"])
    with pytest.raises(SealedDataError):
        load_frame(tmp_path / "does-not-exist.parquet", end="2025-01-01T00:00:00Z")


@pytest.mark.parametrize("kind", ["klines", "fundingRate"])
def test_fapi_rejects_bad_range_and_response_before_cache(tmp_path, monkeypatch, kind):
    monkeypatch.setattr(data_collector, "read_url", lambda _: pytest.fail("unexpected network"))
    with pytest.raises(SealedDataError):
        rest_page("ETHUSDT", kind, "15m", SEALED_MS - 900_000, SEALED_MS, tmp_path)
    if kind == "klines":
        payload = f"[[{SEALED_MS},1,1,1,1,1,{SEALED_MS + 899_999}]]"
    else:
        payload = f'[{{"fundingTime":{SEALED_MS},"fundingRate":"0.01"}}]'
    monkeypatch.setattr(data_collector, "read_url", lambda _: payload.encode())
    with pytest.raises(SealedDataError):
        rest_page("ETHUSDT", kind, "15m", SEALED_MS - 900_000, SEALED_MS - 1, tmp_path)
    assert not list(tmp_path.iterdir())


def test_vision_checks_payload_before_cache(tmp_path, monkeypatch):
    memory = BytesIO()
    with ZipFile(memory, mode="w") as archive:
        archive.writestr("fake.csv", f"{SEALED_MS - 900_000},1,1,1,1,1,{SEALED_MS}\n")
    monkeypatch.setattr(data_collector, "read_url", lambda _: memory.getvalue())
    with pytest.raises(SealedDataError):
        archive_data(Archive("ETHUSDT", "klines", "15m", "2024-12"), tmp_path)
    assert not list(tmp_path.iterdir())


def test_final_development_millisecond_remains_available(tmp_path):
    path = tmp_path / "bars.parquet"
    pd.DataFrame({"open_ms": [SEALED_MS - 900_000], "close_ms": [SEALED_MS - 1]}).to_parquet(path)
    assert load_frame(path).close_ms.iloc[0] == SEALED_MS - 1
