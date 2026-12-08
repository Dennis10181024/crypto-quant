# Phase 3 Binance live-feed smoke

**PASS** at 2026-12-08T09:11:40.117000+00:00 UTC using public Binance USDⓈ-M data and the local paper adapter.

- Heartbeat boundary 2026-12-08T09:00:00+00:00.
- Frozen strategy SHA-256 47c80fa52de40eef50916dca11228c466cbd082f78786987596720826a5b1b59.
- Initial capital 300.00 USDT. Observed paper equity 300.0000 USDT.
- Positions 0. Executions 0. HALT_NEW_ENTRIES False.
- 4H decision cycle False.

- BTCUSDT warm-up contains 300 closed 4H candles, latest close 2026-12-08T07:59:59.999000+00:00.
- ETHUSDT warm-up contains 300 closed 4H candles, latest close 2026-12-08T07:59:59.999000+00:00.
- BTCUSDT latest closed 15m timestamp 2026-12-08T08:59:59.999000+00:00.
- ETHUSDT latest closed 15m timestamp 2026-12-08T08:59:59.999000+00:00.
- BTCUSDT bookTicker bid 47716.7000 and ask 47716.8000.
- ETHUSDT bookTicker bid 1446.3000 and ask 1446.3100.

The keyless test verifies public data, UTC scheduling, frozen hash checks and SQLite telemetry. A smoke heartbeat outside a 4H opening records telemetry without a historical rebalance. Credentialed exchange Demo fills and native stop endpoints require a separate account integration test.

## Historical Mock and independent shadow

The verified Binance USD-M window spans 2025-10-01 00:00 UTC to 2025-11-02 00:00 UTC exclusive. The Mock runs the public-candle clock and exact 15m open execution with modeled 10 bps slippage.

- 192 evaluated 4H timestamps and 384 symbol decisions. Signal parity 100.0%.
- 10 matched execution event keys. Order parity 100.0%. Stop parity 100.0% across 2 reference stop events, 0 missed.
- Net equity tracking error +0.0000000000% of initial capital. Closed-window Demo net return -0.69639%.
- Demo and shadow funding -0.28069738 / -0.28069738 USDT. No unexplained discrepancies. This is a historical fixture with continuous Mock order precision.
