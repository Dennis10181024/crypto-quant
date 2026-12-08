# Phase 2 one-shot OOS preregistration

Locked on 2026-12-08 UTC before requesting or reading any sealed market data. Phase 1.5 was cleanly committed on main and its 58 tests passed. The final timestamp is fixed at the last complete UTC date at registration. All subsequent data collection, reconciliation and execution must use this window.

~~~json
{
  "schema": 1,
  "phase15_commit": "e77269ac15e19647cfbd2eee850e32311aede063",
  "oos_start_utc": "2025-01-01T00:00:00Z",
  "oos_last_day_utc": "2026-12-07",
  "primary": "T2_Trend4H_LO",
  "sha256": {
    "src/crypto_quant/strategies/trend_strategies.py": "47c80fa52de40eef50916dca11228c466cbd082f78786987596720826a5b1b59",
    "src/crypto_quant/trend_engine.py": "ea8184d5e20f6ecc7060ada2becf535e091457c5f903ab03537dd4940ddf92c9",
    "configs/phase1_snr.yaml": "178c01ba181f25cb1ea68a22364b7caa08984edfe8c4b5222e9ca95b5256ac67"
  }
}
~~~

## Decision strategy and data

The sole primary strategy is T2_Trend4H_LO on Binance USDⓈ-M BTCUSDT and ETHUSDT. Closed 4H candles drive the frozen Phase 1.5 policy and the existing target engine. Its three EMA pairs, ATR24, rolling 60-bar volatility, 0.25 score deadzone, 0.12 rebalance deadband, +60% funding throttle, 4 ATR catastrophe stop and 1.0× gross cap are fixed. Taker fee is 5.5 bps per execution, with default 10 bps slippage and 5/20 bps sensitivity. Funding settles on carried positions at 00:00, 08:00 and 16:00 UTC using mark-open notional. Missing mark bars block execution.

Use the verified entire 2024 calendar year only to warm causal indicators. The final 2024 close can issue the first eligible directive for the 2025-01-01 open. The trading state, cooldowns, funding cash flows, accounting and equity start flat at that open, at 1,000 USDT or the 300 USDT pilot sizing. Equity and results before that opening are outside the measurement interval.

## Prespecified gates

All six gates are required for GO to Phase 3 demo paper trading.

| Gate | Requirement |
|---|---|
| 1 | At 10 bps, net return strictly above 0% and net expectancy strictly above 0 USDT |
| 2 | At 20 bps, net return strictly above 0% and net expectancy strictly above 0 USDT |
| 3 | 15-minute marked maximum drawdown at or below 25.0% |
| 4 | 365-day Sharpe at least 0.80 or Calmar strictly greater than the BTC perpetual benchmark |
| 5 | Net return strictly greater than the median exposure-matched random control |
| 6 | The 300 USDT pilot has zero liquidations, maximum marked gross leverage at or below 1.0×, and observed discretionary minimum order notional at least 10 USDT |

## Benchmarks and inference

Non-decision diagnostics are T2_Trend4H_LS, T1_Trend1D_LO, B0_BTC_Perp, B1_EW_Perp, B0_BTC_Spot_Actual and B1_EW_Spot_Actual, plus the spot execution comparison of the frozen primary directives. The passive perpetuals retain Phase 1.5 execution and reserve assumptions. Actual spot benchmarks use official spot candles, zero funding and the Phase 1.5 benchmark convention of 10 bps at entry and terminal mark valuation. B1 enters at equal weights and then drifts.

The spot strategy diagnostic reuses the primary perpetual run's closed-candle target directives, including its admission decisions, and uses official spot execution and valuations. Spot observes the same target instructions even when subsequent independent fills yield different holdings. Resting trade-price stops are replayed on that market. Apply 10 bps slippage and 10 bps spot fee, with 7.5 bps sensitivity and zero funding. Only the perpetual run can trigger the six gates.

Use the frozen Phase 1.5 conditional random construction with seeds 0–99. Permute episode lengths, signed mean weights and timing within symbol with the same execution assumptions. Report nearest-rank p50, p90 and p95 and the exact plus-one upper-tail fraction, including the observed run. It is a conditional descriptive control. Use 2,000 circular bootstrap draws of 14-day UTC return and exit-day episode blocks. Year and symbol attribution follow the recorded closing year and symbol for realized episode PnL, with portfolio yearly returns and drawdown on marked equity.

## Data integrity and one-shot rule

Use only official Binance USDⓈ-M and spot archives for OOS with SHA-256 sidecars where published, using bounded official REST for missing rows. Keep OOS archives and processed data separate from development. No fabricated prices or extensions beyond the locked final date. Candle price and timestamp reconciliation failures, unverified endpoint coverage, and missing scheduled perpetual funding block the replay. Report documented exchange volume differences and verified no-candle intervals separately. If complete-window verification fails, publish the coverage audit and preserve the one-shot evaluation for verified inputs.

Explicit opt-in is required before any sealed data access. The existing development loader and its 2024 cutoff remain unchanged. Freeze the validated processed input manifest before the one-shot replay, then record a run receipt before computing performance. A failed or completed performance attempt stays recorded. Do not rerun, reselect, change thresholds or evaluate a shorter window after inspection.
