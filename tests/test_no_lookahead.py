import numpy as np
import pandas as pd

from crypto_quant.config import BAR_MS, DEV_START_UTC, FUND_MS, load_settings
from crypto_quant.data_quality import resample
from crypto_quant.strategy_snr import generate


def _synthetic():
    rng = np.random.default_rng(629)
    n = 18_000
    first = pd.Timestamp(DEV_START_UTC).value // 1_000_000
    close = 100 * np.exp(np.cumsum(rng.normal(0.00005, 0.003, n)))
    opening = np.r_[100, close[:-1]] * (1 + rng.normal(0, 0.0001, n))
    low = np.minimum(opening, close) * (1 - rng.uniform(0.0003, 0.0017, n))
    high = np.maximum(opening, close) * (1 + rng.uniform(0.0003, 0.0017, n))
    grid = first + np.arange(n) * BAR_MS
    bars = pd.DataFrame({"open_ms": grid, "close_ms": grid + BAR_MS - 1, "open": opening,
                         "high": high, "low": low, "close": close, "volume": rng.lognormal(6, 0.5, n)})
    schedule = np.arange(first, grid[-1] + 1, FUND_MS)
    funding = pd.DataFrame({"source_ms": schedule + 2, "settlement_ms": schedule,
                            "funding_rate": rng.normal(0.00002, 0.0002, len(schedule))})
    return bars, funding


def _inputs(bars, funding):
    return {"15m": bars, "1h": resample(bars, "1h"), "4h": resample(bars, "4h"), "funding": funding}


def test_future_price_and_funding_changes_leave_levels_setups_and_export_features_identical():
    bars, funding = _synthetic()
    config = load_settings()
    idx = 12_345  # A cutoff inside both a 1H and a 4H bar.
    cut = bars.close_ms.iloc[idx]
    reference = generate("BTCUSDT", _inputs(bars, funding), config, audit=True)

    changed = bars.copy()
    later = changed.close_ms > cut
    scales = np.linspace(4, 12, later.sum())
    changed.loc[later, ["open", "high", "low", "close", "volume"]] *= scales[:, None]
    altered_funding = funding.copy()
    altered_funding.loc[altered_funding.source_ms > cut, "funding_rate"] = 0.05
    revised = generate("BTCUSDT", _inputs(changed, altered_funding), config, audit=True)
    assert [item for item in reference.level_events if item[0] <= idx] == [
        item for item in revised.level_events if item[0] <= idx]
    assert reference.level_events != revised.level_events
    old = [j for j, setup in enumerate(reference.setups) if setup.signal_idx <= idx]
    new = [j for j, setup in enumerate(revised.setups) if setup.signal_idx <= idx]
    assert len(old) >= 4
    assert [reference.setups[j] for j in old] == [revised.setups[j] for j in new]
    pd.testing.assert_frame_equal(pd.DataFrame([reference.features[j] for j in old]),
                                  pd.DataFrame([revised.features[j] for j in new]), check_exact=True)
    np.testing.assert_array_equal(np.stack([reference.sequences[j] for j in old]),
                                  np.stack([revised.sequences[j] for j in new]))
