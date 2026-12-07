# Crypto Quant Phase 1

Sealed development replay for BTCUSDT and ETHUSDT Binance USDⓈ-M perpetuals. The only research window is 2020–2024 UTC. Download requests, archive and REST caches, Parquet inputs and the CLI enforce the January 2025 seal.

## Run on Windows

From the repo root, using 64-bit Windows Python 3.10 or later and PowerShell:

    .\scripts\run.ps1 all

Use an explicit Python executable when multiple Python installations are on PATH:

    .\scripts\run.ps1 all -Python 'C:\Path\To\Python\python.exe'

The script creates the repo-local .venv and installs its declared dependencies when required. The individual actions are collect, verify, test and research. Collect uses concurrent, resumable Binance Vision monthly archives, official SHA-256 sidecars, daily archives for missing trade/mark bars, and bounded Binance FAPI calls for remaining gaps. Verify rehashes cached inputs, rebuilds the closed-bar UTC tables and compares results against the official native January/July archives. Research reads only the hashed processed inputs. It requires no API credentials and submits no live orders.

The package reads market data from [Binance Public Data](https://github.com/binance/binance-public-data) and uses the bounded exchange fallback documented in the [Binance USDⓈ-M REST API](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data).

## Outputs

| File | Content |
|---|---|
| [Data quality](artifacts/verification/data_quality.md) | Coverage, two mark gaps per symbol, native timeframe reconciliation and raw checksums |
| [Development report](artifacts/development/phase1_snr_report.md) | Net performance, controls, diagnostics, uncertainty and verdict |
| [Machine-readable metrics](artifacts/development/phase1_snr_metrics.json) | Full-precision results and every randomized seed |
| [Pytest transcript](artifacts/verification/pytest.txt) | Seal, causal mutation and execution tests |
| data/processed/snr_pattern_db.parquet | One feature and label row per setup |
| data/processed/snr_pattern_db.sqlite | Identical rows in the indexed setups table |
| data/processed/snr_pattern_sequences.npz | setup_id, sequence and fields arrays |

Raw caches and processed data are reproducible local outputs excluded from Git. Input and pattern manifests record their SHA-256 hashes. The NPZ stores float32 arrays with shape (number of candidates, 30, 8), keyed by setup_id. NumPy can load it with allow_pickle=False.

## Definitions

The [fixed configuration](configs/phase1_snr.yaml) defines the requested trading costs and order rules. Closed bars drive SNR detection and setup features, then orders become eligible at the next bar. Missing mark observations retain null values and block trading for the affected symbol and bar. Funding uses the exact settlement schedule, with Binance source-time offsets retained for the point-in-time feature calculation.

The three exit scenarios use a shared admitted entry cohort. The top-level pattern outcomes are independent per-setup replay labels and preserve all qualifying geometric candidates, including candidates outside the macro trend filter. The portfolio fields identify baseline E1 admission and fills. A fill or intrabar exit timestamp identifies the containing bar. The exit phase distinguishes a bar-open, intrabar or bar-close event.

The replay uses OHLC and mark-price data, continuous order quantities and a fixed maintenance fraction. The research report documents execution conventions and both raw and exposure-standardized random controls.
