# Phase 3 shadow parity

Gate **PASS**.

Run identity **c448a0edcc304f4e91461ffc4edaea68** with adapter **historical-paper-1bps-fixture**.

Checked UTC 2025-10-22T00:00:05+00:00.

Live readiness **INSUFFICIENT**. Verified private Demo native stop fills **0 / 5**.

Measured UTC window 2025-10-01T00:00:00+00:00 to 2025-10-22T00:00:00+00:00 (exclusive).

| Measure                          | Observed                                                                                            |
|----------------------------------|-----------------------------------------------------------------------------------------------------|
| live_readiness_gate              | INSUFFICIENT                                                                                        |
| native_stop_samples              | 0                                                                                                   |
| required_native_stop_samples     | 5                                                                                                   |
| active_stop_protection_pct       | 100.0                                                                                               |
| active_stop_checks               | 1037                                                                                                |
| signal_parity                    | 100.0                                                                                               |
| signal_pair_parity               | 100.0                                                                                               |
| signal_parity_pct                | 100.0                                                                                               |
| action_parity_pct                | 100.0                                                                                               |
| order_spec_parity                | 100.0                                                                                               |
| spec_order_samples               | 7                                                                                                   |
| missing_sizing_contexts          | 0                                                                                                   |
| fee_funding_attribution_diff     | {'fee_usdt': np.float64(-0.0007056978323998209), 'funding_usdt': np.float64(-0.003149761259992445)} |
| realized_vs_modeled_slippage_bps | {'realized': 5.487603826059726, 'modeled': 10.0, 'difference': -4.512396173940274}                  |
| warmup_anchors_utc               | [{'effective': '2025-10-01T00:00:00+00:00', 'anchor': '2025-04-17T08:00:00+00:00'}]                 |
| order_parity                     | 77.77777777777779                                                                                   |
| stop_parity                      | 100.0                                                                                               |
| uncovered_15m                    | 0                                                                                                   |
| signals                          | 252                                                                                                 |
| signal_timestamps                | 126                                                                                                 |
| order_keys                       | 9                                                                                                   |
| missed_stops                     | 0                                                                                                   |
| explained_order_differences      | 0                                                                                                   |
| unexplained_order_differences    | 0                                                                                                   |
| shadow_order_drift_count         | 2                                                                                                   |
| shadow_action_drift_count        | 0                                                                                                   |
| expected_stops                   | 2                                                                                                   |
| slippage_bps                     | 5.487603826059726                                                                                   |
| demo_fees                        | 1.3225382138276                                                                                     |
| shadow_fees                      | 1.3232439116599999                                                                                  |
| demo_funding                     | -1.316534066038692                                                                                  |
| shadow_funding                   | -1.3133843047786995                                                                                 |
| demo_return                      | -0.006175385221243723                                                                               |
| shadow_return                    | -0.007029147157625371                                                                               |
| realized_slippage_return         | -0.006305390233949937                                                                               |
| net_return_tracking_error        | 0.0008537619363816473                                                                               |
| realized_slippage_tracking_error | 0.00013000501270621356                                                                              |

Slippage is notional-weighted. Shadow uses the frozen 10 bps model and a second replay at the observed average adverse slippage, floored at zero. The last real marked equity is measured before the shadow engine's synthetic terminal close. The hard gate checks signals, cooldown and deadband, and each bar's order sizing from recorded Demo state. The 10 bps path's order and stop drift are model tracking metrics. Missing historical sizing state leaves the hard gate insufficient.

## stop_slippage_bps

| Measure              |     Observed |
|----------------------|--------------|
| fills                |  2           |
| median               | 10           |
| modeled              | 10           |
| median_minus_modeled |  8.88178e-15 |
| mean                 | 10           |
| p95                  | 10           |
| worst                | 10           |
| worst_minus_modeled  |  8.88178e-15 |

## fee_funding_equity_attribution

Deltas are Demo minus shadow in USDT. Fees and slippage are costs. Reference-price PnL uses recorded reference fills and the last closed mark for any remaining quantity. Demo equity is independently rebuilt from its own fills, fees and settlements at every completed 15m close. An absolute residual above 0.01 USDT or missing Demo ledger evidence fails reconciliation.

| Measure                             |    Observed |
|-------------------------------------|-------------|
| equity_delta_usdt                   |  1.28064290 |
| starting_equity_delta_usdt          |  0.00000000 |
| fee_delta_usdt                      | -0.00070570 |
| funding_delta_usdt                  | -0.00314976 |
| execution_slippage_delta_usdt       | -1.08514697 |
| reference_pnl_delta_usdt            |  0.19794000 |
| unattributed_equity_delta_usdt      |  0.00000000 |
| unattributed_demo_equity_delta_usdt |  0.00000000 |
| reconciled                          |  1.00000000 |

### Order cost deltas

| Bar UTC                   | Symbol   | Side   | Reason    |   Fee delta |   Slippage delta |
|---------------------------|----------|--------|-----------|-------------|------------------|
| 2025-10-01T16:00:00+00:00 | BTCUSDT  | buy    | entry     | -0.00011619 |      -0.21125970 |
| 2025-10-02T08:00:00+00:00 | BTCUSDT  | buy    | resize_up | -0.00005863 |      -0.10659969 |
| 2025-10-02T20:00:00+00:00 | BTCUSDT  | buy    | resize_up | -0.00005979 |      -0.10870902 |
| 2025-10-03T00:00:00+00:00 | ETHUSDT  | buy    | entry     | -0.00010870 |      -0.19764297 |
| 2025-10-03T16:00:00+00:00 | BTCUSDT  | buy    | resize_up | -0.00006051 |      -0.11001465 |
| 2025-10-04T04:00:00+00:00 | ETHUSDT  | buy    | resize_up |  0.00237570 |      -0.16502886 |
| 2025-10-07T00:00:00+00:00 | ETHUSDT  | buy    | resize_up | -0.00267757 |      -0.18589207 |

### Funding deltas

| Settlement UTC            | Symbol   |        Demo |      Shadow |   Signed delta |
|---------------------------|----------|-------------|-------------|----------------|
| 2025-10-04T08:00:00+00:00 | ETHUSDT  | -0.00296639 | -0.00293380 |    -0.00003260 |
| 2025-10-04T16:00:00+00:00 | ETHUSDT  | -0.01944730 | -0.01923359 |    -0.00021371 |
| 2025-10-05T00:00:00+00:00 | ETHUSDT  | -0.02351437 | -0.02325597 |    -0.00025840 |
| 2025-10-05T08:00:00+00:00 | ETHUSDT  | -0.04190468 | -0.04144419 |    -0.00046049 |
| 2025-10-05T16:00:00+00:00 | ETHUSDT  | -0.04002459 | -0.03958476 |    -0.00043983 |
| 2025-10-06T00:00:00+00:00 | ETHUSDT  | -0.03241576 | -0.03205954 |    -0.00035622 |
| 2025-10-06T08:00:00+00:00 | ETHUSDT  | -0.04123483 | -0.04078170 |    -0.00045313 |
| 2025-10-06T16:00:00+00:00 | ETHUSDT  | -0.04251033 | -0.04204319 |    -0.00046715 |
| 2025-10-07T00:00:00+00:00 | ETHUSDT  | -0.04261002 | -0.04214178 |    -0.00046824 |

## Differences

None recorded.

## Order drift against the independent 10 bps shadow

- 2025-10-04T04:00:00+00:00 ETHUSDT buy resize_up demo=[0.042] shadow=[0.041]
- 2025-10-07T00:00:00+00:00 ETHUSDT buy resize_up demo=[0.043] shadow=[0.044]

## Venue constraints

- 2025-10-01T16:00:00+00:00 BTCUSDT buy entry 0.00203241368159 → 0.002 (venue_step)
- 2025-10-02T08:00:00+00:00 BTCUSDT buy resize_up 0.00181707594704 → 0.001 (venue_step)
- 2025-10-02T20:00:00+00:00 BTCUSDT buy resize_up 0.00181536209857 → 0.001 (venue_step)
- 2025-10-03T00:00:00+00:00 ETHUSDT buy entry 0.0499874208998 → 0.049 (venue_step)
- 2025-10-03T16:00:00+00:00 BTCUSDT buy resize_up 0.00151547290117 → 0.001 (venue_step)
- 2025-10-04T04:00:00+00:00 ETHUSDT buy resize_up 0.0420122141062 → 0.042 (venue_step)
- 2025-10-07T00:00:00+00:00 ETHUSDT buy resize_up 0.0434576285556 → 0.043 (venue_step)

## Runner events

None recorded.
