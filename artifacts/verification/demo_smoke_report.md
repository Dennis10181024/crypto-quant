# Phase 3.1 Binance live-feed smoke

**PASS** at 2026-12-08T10:02:48.571000+00:00 UTC using public Binance USDⓈ-M data and the local paper adapter.

- Heartbeat boundary 2026-12-08T10:00:00+00:00.
- Saved warm-up anchor 2026-06-24T16:00:00+00:00.
- Frozen strategy SHA-256 47c80fa52de40eef50916dca11228c466cbd082f78786987596720826a5b1b59.
- Initial capital 300.00 USDT. Observed paper equity 300.0000 USDT.
- Positions 0. Executions 0. HALT_NEW_ENTRIES False.
- 4H decision cycle False.

- BTCUSDT warm-up contains 1000 closed 4H candles, latest close 2026-12-08T07:59:59.999000+00:00.
- ETHUSDT warm-up contains 1000 closed 4H candles, latest close 2026-12-08T07:59:59.999000+00:00.
- BTCUSDT latest closed 15m timestamp 2026-12-08T09:59:59.999000+00:00.
- ETHUSDT latest closed 15m timestamp 2026-12-08T09:59:59.999000+00:00.
- BTCUSDT bookTicker bid 47452.8000 and ask 47452.9000.
- ETHUSDT bookTicker bid 1440.2400 and ask 1440.2500.

## Mainnet exchangeInfo overlay

The read-only public snapshot was saved in SQLite and applied to this paper heartbeat.

- BTCUSDT stepSize 0.001, tickSize 0.10, MIN_NOTIONAL 50 USDT. Cache boundary 2026-12-08T10:00:00+00:00.
- ETHUSDT stepSize 0.001, tickSize 0.01, MIN_NOTIONAL 20 USDT. Cache boundary 2026-12-08T10:00:00+00:00.

The keyless test verifies public data, UTC scheduling, frozen hash checks and SQLite telemetry. A smoke heartbeat outside a 4H opening records telemetry without a historical rebalance. Credentialed exchange Demo fills and native stop endpoints require a separate account integration test.
