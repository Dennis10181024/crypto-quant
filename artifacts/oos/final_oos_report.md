# Phase 2 one-shot out-of-sample report

**GO to Phase 3 (24/7 Demo Paper Trading).**

Primary **T2_Trend4H_LO**. Frozen OOS interval **2025-01-01T00:00:00+00:00** inclusive to **2026-12-08T00:00:00+00:00** exclusive. All six preregistered gates passed.

## Preregistered decision

| Gate   | Requirement                                              | Result   | Observed                                            |
|--------|----------------------------------------------------------|----------|-----------------------------------------------------|
| 1      | Net return and expectancy positive at 10 bps             | PASS     | 19.1532% and 4.16375 USDT per trade                 |
| 2      | Net return and expectancy positive at 20 bps             | PASS     | 16.1009% and 3.50019 USDT per trade                 |
| 3      | MDD at or below 25%                                      | PASS     | 15.9666%                                            |
| 4      | Sharpe at least 0.80 or Calmar above BTC perpetual       | PASS     | Sharpe 0.76248, Calmar 0.59393 vs BTC perp -0.47683 |
| 5      | Net return beats random p50                              | PASS     | 19.1532% vs -13.5560%                               |
| 6      | 300 USDT order floor, leverage cap and zero liquidations | PASS     | 0 liquidations, 0.8450162×, 35.53626 USDT minimum   |

## Main OOS performance

| Run                    | Net return   | Gross return   | CAGR      | MDD      | Recovery days   | Days underwater   | Sharpe 365d   | Sortino   | Calmar   |
|------------------------|--------------|----------------|-----------|----------|-----------------|-------------------|---------------|-----------|----------|
| T2_Trend4H_LO          | 19.1532%     | 25.0311%       | 9.4830%   | 15.9666% | —               | 480.83333         | 0.76248       | 1.29056   | 0.59393  |
| T2_Trend4H_LS          | 7.1966%      | 14.6138%       | 3.6582%   | 24.9678% | —               | 480.83333         | 0.31269       | 0.51072   | 0.14652  |
| T1_Trend1D_LO          | -14.0704%    | -9.8900%       | -7.5404%  | 21.9537% | —               | 497.73958         | -0.40923      | -0.56920  | -0.34347 |
| B0_BTC_Perp            | -53.4906%    | -45.4283%      | -32.6838% | 68.5439% | —               | 427.20833         | -0.64714      | -0.88160  | -0.47683 |
| B1_EW_Perp             | -56.6210%    | -49.4756%      | -35.0656% | 71.2836% | —               | 480.84375         | -0.53658      | -0.74662  | -0.49192 |
| B0_BTC_Spot_Actual     | -49.3666%    | -49.2667%      | -29.6612% | 67.2028% | —               | 427.20833         | -0.54998      | -0.75160  | -0.44137 |
| B1_EW_Spot_Actual      | -53.0893%    | -52.9894%      | -32.3842% | 70.0668% | —               | 427.20833         | -0.46110      | -0.64322  | -0.46219 |
| T2_Trend4H_LO_Spot     | 17.7363%     | 23.7197%       | 8.8079%   | 16.1766% | —               | 480.81250         | 0.71431       | 1.20880   | 0.54448  |
| T2_Trend4H_LO_Spot_BNB | 18.5221%     | 23.7752%       | 9.1827%   | 15.8812% | —               | 480.81250         | 0.74128       | 1.25853   | 0.57822  |
| Random p50             | -13.5560%    | -9.6246%       | -7.2546%  | 21.6252% | 194.88542       | 480.97917         | -0.62099      | -0.84754  | -0.29953 |
| Random p90             | 9.8354%      | 14.8241%       | 4.9696%   | 30.9321% | 499.15625       | 699.55208         | 0.47647       | 0.74272   | 0.30451  |
| Random p95             | 12.3094%     | 17.4161%       | 6.1855%   | 32.8786% | 499.31250       | 700.31250         | 0.58122       | 0.92355   | 0.42339  |

| Run                    | Closed   | Net win rate   | Payoff   | Exp. R   | Exp. USDT   | PF      | Avg long   | Avg short   | Annual turnover   |
|------------------------|----------|----------------|----------|----------|-------------|---------|------------|-------------|-------------------|
| T2_Trend4H_LO          | 46       | 23.9130%       | 5.61367  | 0.08742  | 4.16375     | 1.76429 | 11.4601%   | 0.0000%     | 1346.6468%        |
| T2_Trend4H_LS          | 93       | 18.2796%       | 5.17473  | -0.11809 | 0.77383     | 1.15750 | 11.4602%   | 5.9917%     | 2235.9983%        |
| T1_Trend1D_LO          | 16       | 43.7500%       | 0.73671  | -0.16058 | -8.79400    | 0.57300 | 19.7823%   | 0.0000%     | 794.0659%         |
| B0_BTC_Perp            | 1        | 0.0000%        | —        | —        | -534.90557  | 0.00000 | 99.9391%   | 0.0000%     | 87.5327%          |
| B1_EW_Perp             | 2        | 0.0000%        | —        | —        | -283.10484  | 0.00000 | 99.9238%   | 0.0000%     | 92.2879%          |
| B0_BTC_Spot_Actual     | 1        | 0.0000%        | —        | —        | -493.66633  | 0.00000 | 100.0000%  | 0.0000%     | 55.0833%          |
| B1_EW_Spot_Actual      | 2        | 0.0000%        | —        | —        | -265.44673  | 0.00000 | 100.0000%  | 0.0000%     | 59.7398%          |
| T2_Trend4H_LO_Spot     | 47       | 23.4043%       | 5.41788  | 0.07300  | 3.77367     | 1.65546 | 11.3729%   | 0.0000%     | 1384.2317%        |
| T2_Trend4H_LO_Spot_BNB | 47       | 23.4043%       | 5.54851  | 0.08299  | 3.94087     | 1.69538 | 11.3722%   | 0.0000%     | 1383.9367%        |
| Random p50             | 46.00000 | 41.3043%       | 0.85578  | —        | -2.94695    | 0.62708 | 11.4178%   | 0.0000%     | 1127.2978%        |
| Random p90             | 46.00000 | 50.0000%       | 1.43279  | —        | 2.13813     | 1.31248 | 11.6097%   | 0.0000%     | 1135.6887%        |
| Random p95             | 46.00000 | 54.3478%       | 1.77830  | —        | 2.67596     | 1.42018 | 11.6448%   | 0.0000%     | 1138.2907%        |

MDD uses marked 15m equity. Recovery runs from the deepest trough to its previous peak. An unrecovered trough has no recovery time. Days underwater measures peak to recovery or the end of the test. Sharpe and Sortino use UTC days and 365-day annualization. Gross keeps booked quantities and removes funding and execution friction. Turnover is two-way executed notional per average equity-year. One trade is an entire position episode. R divides net PnL by committed protective-stop risk. The passive and random rows have no strategy R denominator.

## Actual Binance Spot versus perpetual execution

| Run                    | Price PnL   | Taker / spot fees   | Slippage   | Net funding   | Net PnL   | Net return   | Sharpe 365d   | MDD      |
|------------------------|-------------|---------------------|------------|---------------|-----------|--------------|---------------|----------|
| T2_Trend4H_LO          | 250.31051   | 16.04395            | 29.17106   | -13.56306     | 191.53244 | 19.1532%     | 0.76248       | 15.9666% |
| T2_Trend4H_LO_Spot     | 237.19736   | 29.91727            | 29.91751   | 0.00000       | 177.36259 | 17.7363%     | 0.71431       | 16.1766% |
| T2_Trend4H_LO_Spot_BNB | 237.75181   | 22.51319            | 30.01782   | 0.00000       | 185.22081 | 18.5221%     | 0.74128       | 15.8812% |

The spot diagnostic replays the same time-stamped primary target directives against official Binance Spot candle prices. Spot prices, independent fills and stop execution can change realized holdings. Spot carries zero funding and uses 10 bps slippage with the indicated 10 bps or 7.5 bps fee. The passive actual spot benchmarks use 10 bps at entry and terminal valuation. Perpetual benchmarks use the frozen Phase 1.5 methodology.

- **T2_Trend4H_LO_Spot** avoided 13.5631 USDT in signed net perpetual funding costs. Its realized fees changed by +13.8733 USDT, and net PnL changed by -14.1699 USDT. Funding savings fell short of the fee change.
- **T2_Trend4H_LO_Spot_BNB** avoided 13.5631 USDT in signed net perpetual funding costs. Its realized fees changed by +6.4692 USDT, and net PnL changed by -6.3116 USDT. Funding savings exceeded the fee change.

Frozen directive stream SHA-256 **9027db3acc1c9f7db0ddce3bbb64e320604b95183373cfa273e8de402e4beab9** across 4,236 strategy close times.

## Calendar years

Annual returns and drawdowns use marked portfolio equity. Realized trade and attribution rows use the closing year. The 2026 row ends at the locked UTC boundary.

### 2025

| Run                    | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Net win rate   | Exp. USDT   | Price PnL   | Taker / spot fees   | Slippage   | Net funding   | Net PnL   |
|------------------------|--------------|----------------|----------|---------------|----------|----------------|-------------|-------------|---------------------|------------|---------------|-----------|
| T2_Trend4H_LO          | 17.8943%     | 21.1063%       | 8.9750%  | 1.33480       | 25       | 24.0000%       | 7.15773     | 211.06286   | 8.32515             | 15.13685   | -8.65756      | 178.94330 |
| T2_Trend4H_LS          | 2.3581%      | 6.8406%        | 14.3502% | 0.22894       | 57       | 15.7895%       | 0.41371     | 68.40640    | 13.90934            | 25.28978   | -5.62579      | 23.58149  |
| T1_Trend1D_LO          | -8.6936%     | -5.6690%       | 16.6475% | -0.41113      | 10       | 40.0000%       | -8.69358    | -56.68958   | 5.20341             | 9.46070    | -15.58207     | -86.93576 |
| B0_BTC_Perp            | -11.1715%    | -5.5064%       | 36.1405% | -0.07635      | 0        | —              | —           | 0           | 0                   | 0          | 0             | 0         |
| B1_EW_Perp             | -13.2206%    | -8.0107%       | 45.6286% | 0.00349       | 0        | —              | —           | 0           | 0                   | 0          | 0             | 0         |
| B0_BTC_Spot_Actual     | -6.4283%     | -6.3284%       | 35.7631% | 0.04832       | 0        | —              | —           | 0           | 0                   | 0          | 0             | 0         |
| B1_EW_Spot_Actual      | -8.7434%     | -8.6435%       | 45.0093% | 0.09703       | 0        | —              | —           | 0           | 0                   | 0          | 0             | 0         |
| T2_Trend4H_LO_Spot     | 17.7996%     | 20.8238%       | 9.0357%  | 1.32545       | 25       | 24.0000%       | 7.11983     | 208.23795   | 15.12103            | 15.12124   | 0.00000       | 177.99568 |
| T2_Trend4H_LO_Spot_BNB | 18.2035%     | 20.8543%       | 8.9275%  | 1.35325       | 25       | 24.0000%       | 7.28139     | 208.54279   | 11.36052            | 15.14757   | 0.00000       | 182.03470 |

### 2026 YTD

| Run                    | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Net win rate   | Exp. USDT   | Price PnL   | Taker / spot fees   | Slippage   | Net funding   | Net PnL    |
|------------------------|--------------|----------------|----------|---------------|----------|----------------|-------------|-------------|---------------------|------------|---------------|------------|
| T2_Trend4H_LO          | 1.0678%      | 3.2408%        | 9.9806%  | 0.15166       | 21       | 23.8095%       | 0.59948     | 39.24765    | 7.71880             | 14.03421   | -4.90551      | 12.58914   |
| T2_Trend4H_LS          | 4.7270%      | 7.2755%        | 14.5787% | 0.40247       | 36       | 22.2222%       | 1.34402     | 77.73156    | 9.68222             | 17.60411   | -2.06034      | 48.38488   |
| T1_Trend1D_LO          | -5.8888%     | -4.4747%       | 12.4784% | -0.41661      | 6        | 50.0000%       | -8.96137    | -42.21045   | 2.70047             | 4.90991    | -3.94742      | -53.76824  |
| B0_BTC_Perp            | -47.6413%    | -42.2482%      | 58.8898% | -1.17318      | 1        | 0.0000%        | -534.90557  | -454.28266  | 0.83813             | 0.76182    | -79.02296     | -534.90557 |
| B1_EW_Perp             | -50.0123%    | -45.0758%      | 60.8453% | -1.11595      | 2        | 0.0000%        | -283.10484  | -494.75641  | 0.81588             | 0.74158    | -69.89581     | -566.20968 |
| B0_BTC_Spot_Actual     | -45.8882%    | -45.8392%      | 57.6914% | -1.10046      | 1        | 0.0000%        | -493.66633  | -492.66733  | 0.99900             | 0.00000    | 0.00000       | -493.66633 |
| B1_EW_Spot_Actual      | -48.5948%    | -48.5416%      | 59.8903% | -1.05958      | 2        | 0.0000%        | -265.44673  | -529.89446  | 0.99900             | 0.00000    | 0.00000       | -530.89346 |
| T2_Trend4H_LO_Spot     | -0.0537%     | 2.3968%        | 10.1311% | 0.05969       | 22       | 22.7273%       | -0.02878    | 28.95941    | 14.79624            | 14.79627   | 0.00000       | -0.63310   |
| T2_Trend4H_LO_Spot_BNB | 0.2695%      | 2.4169%        | 9.9389%  | 0.08628       | 22       | 22.7273%       | 0.14482     | 29.20902    | 11.15266            | 14.87025   | 0.00000       | 3.18611    |

## BTC and ETH attribution

| Run                              | Closed   | Net win rate   | Exp. USDT   | Price PnL   | Taker / spot fees   | Slippage   | Net funding   | Net PnL    |
|----------------------------------|----------|----------------|-------------|-------------|---------------------|------------|---------------|------------|
| T2_Trend4H_LO · BTCUSDT          | 24       | 25.0000%       | 0.58853     | 42.41019    | 8.27946             | 15.05361   | -4.95251      | 14.12461   |
| T2_Trend4H_LO · ETHUSDT          | 22       | 22.7273%       | 8.06399     | 207.90031   | 7.76449             | 14.11745   | -8.61055      | 177.40783  |
| T2_Trend4H_LS · BTCUSDT          | 51       | 15.6863%       | -0.60871    | 5.22947     | 12.29995            | 22.36355   | -1.61042      | -31.04446  |
| T2_Trend4H_LS · ETHUSDT          | 42       | 21.4286%       | 2.45264     | 140.90849   | 11.29161            | 20.53034   | -6.07571      | 103.01083  |
| T1_Trend1D_LO · BTCUSDT          | 8        | 50.0000%       | -8.46951    | -44.77364   | 4.16656             | 7.57552    | -11.24036     | -67.75607  |
| T1_Trend1D_LO · ETHUSDT          | 8        | 37.5000%       | -9.11849    | -54.12639   | 3.73733             | 6.79509    | -8.28912      | -72.94793  |
| B0_BTC_Perp · BTCUSDT            | 1        | 0.0000%        | -534.90557  | -454.28266  | 0.83813             | 0.76182    | -79.02296     | -534.90557 |
| B0_BTC_Perp · ETHUSDT            | 0        | —              | —           | 0           | 0                   | 0          | 0             | 0          |
| B1_EW_Perp · BTCUSDT             | 1        | 0.0000%        | -268.44044  | -228.06723  | 0.41855             | 0.38045    | -39.57420     | -268.44044 |
| B1_EW_Perp · ETHUSDT             | 1        | 0.0000%        | -297.76925  | -266.68918  | 0.39732             | 0.36114    | -30.32161     | -297.76925 |
| B0_BTC_Spot_Actual · BTCUSDT     | 1        | 0.0000%        | -493.66633  | -492.66733  | 0.99900             | 0.00000    | 0.00000       | -493.66633 |
| B0_BTC_Spot_Actual · ETHUSDT     | 0        | —              | —           | 0           | 0                   | 0          | 0             | 0          |
| B1_EW_Spot_Actual · BTCUSDT      | 1        | 0.0000%        | -246.83317  | -246.33367  | 0.49950             | 0.00000    | 0.00000       | -246.83317 |
| B1_EW_Spot_Actual · ETHUSDT      | 1        | 0.0000%        | -284.06029  | -283.56079  | 0.49950             | 0.00000    | 0.00000       | -284.06029 |
| T2_Trend4H_LO_Spot · BTCUSDT     | 24       | 25.0000%       | 0.73947     | 47.83541    | 15.04406            | 15.04410   | 0.00000       | 17.74725   |
| T2_Trend4H_LO_Spot · ETHUSDT     | 23       | 21.7391%       | 6.93980     | 189.36196   | 14.87322            | 14.87340   | 0.00000       | 159.61534  |
| T2_Trend4H_LO_Spot_BNB · BTCUSDT | 24       | 25.0000%       | 0.90354     | 48.09804    | 11.31984            | 15.09317   | 0.00000       | 21.68503   |
| T2_Trend4H_LO_Spot_BNB · ETHUSDT | 23       | 21.7391%       | 7.11025     | 189.65378   | 11.19335            | 14.92465   | 0.00000       | 163.53578  |

Fee and slippage columns are debits shown as positive amounts. Funding is signed. Realized price PnL uses the same reference prices across the execution-cost decomposition.

## Prespecified random control

| Run           | Net return   | Sharpe 365d   | Closed   | Avg long   | Avg short   | Mean hold h   |
|---------------|--------------|---------------|----------|------------|-------------|---------------|
| T2_Trend4H_LO | 19.1532%     | 0.76248       | 46       | 11.4601%   | 0.0000%     | 146.58152     |
| Random p50    | -13.5560%    | -0.62099      | 46.00000 | 11.4178%   | 0.0000%     | 146.58152     |
| Random p90    | 9.8354%      | 0.47647       | 46.00000 | 11.6097%   | 0.0000%     | 146.58152     |
| Random p95    | 12.3094%     | 0.58122       | 46.00000 | 11.6448%   | 0.0000%     | 146.58152     |

Exact plus-one upper-tail Monte Carlo fraction **2/101 = 0.01980198**. The primary beat p90 (9.8354%). The decision uses p50. The conditional null preserves observed episode lengths and mean signed weights within symbol, reshuffles timing and uses scheduled exits. Execution can change realized exposure or holding length.

## Stress and pilot

| Run                | Net return   | MDD      | Sharpe 365d   | PF      | Exp. USDT   | Closed   | Min order USDT   | Small orders skipped   | Max marked gross   | Cap exits   | Liquidations   |
|--------------------|--------------|----------|---------------|---------|-------------|----------|------------------|------------------------|--------------------|-------------|----------------|
| 5 bps              | 20.7089%     | 15.3732% | 0.81535       | 1.85482 | 4.50194     | 46       | 118.53275        | 0                      | 0.8449365×         | 0           | 0              |
| 10 bps             | 19.1532%     | 15.9666% | 0.76248       | 1.76429 | 4.16375     | 46       | 118.45419        | 0                      | 0.8450162×         | 0           | 0              |
| 20 bps             | 16.1009%     | 17.1412% | 0.65716       | 1.60316 | 3.50019     | 46       | 118.29706        | 0                      | 0.8451756×         | 0           | 0              |
| 300 USDT at 10 bps | 19.1532%     | 15.9666% | 0.76248       | 1.76429 | 1.24912     | 46       | 35.53626         | 0                      | 0.8450162×         | 0           | 0              |

The order floor covers entries and discretionary adjustments. Protective and forced reduce-only exits can flatten residual dust. The simulation uses continuous sizes and marked 15m leverage snapshots.

### 95% uncertainty intervals

2,000 circular moving-block draws with 14 UTC days and matching exit-day trade totals.

| Metric      | Lower     | Upper    | Valid draws   |
|-------------|-----------|----------|---------------|
| Net return  | -15.3792% | 86.1776% | 2000          |
| Sharpe 365d | -0.74410  | 2.22456  | 2000          |
| Exp. R      | -0.30977  | 0.59105  | 2000          |
| Exp. USDT   | -3.40692  | 13.39548 | 2000          |

## Trade ledger and demo parity

Median holding time **94.37500 h**, maximum **612.25000 h**, and maximum consecutive losses **10**. The primary sent **151** executed orders, including 0 terminal flatten orders. Excluding terminal flattening, the cadence was **6.5099 orders per average calendar month**.

| Trade                 | Symbol   | Filled UTC                | Exited UTC                | Exit        | Hours     | Net USDT   |
|-----------------------|----------|---------------------------|---------------------------|-------------|-----------|------------|
| ETHUSDT-1736020800000 | ETHUSDT  | 2025-01-04T20:00:00+00:00 | 2025-01-07T14:45:00+00:00 | stop        | 67.00000  | -10.30193  |
| BTCUSDT-1736107200000 | BTCUSDT  | 2025-01-05T20:00:00+00:00 | 2025-01-07T15:30:00+00:00 | stop        | 43.75000  | -7.90393   |
| BTCUSDT-1737014400000 | BTCUSDT  | 2025-01-16T08:00:00+00:00 | 2025-01-19T23:30:00+00:00 | stop        | 87.75000  | -6.47054   |
| BTCUSDT-1738238400000 | BTCUSDT  | 2025-01-30T12:00:00+00:00 | 2025-02-01T08:00:00+00:00 | signal_exit | 44.00000  | -4.14252   |
| BTCUSDT-1742918400000 | BTCUSDT  | 2025-03-25T16:00:00+00:00 | 2025-03-28T08:00:00+00:00 | signal_exit | 64.00000  | -3.93242   |
| BTCUSDT-1745049600000 | BTCUSDT  | 2025-04-19T08:00:00+00:00 | 2025-05-05T01:30:00+00:00 | stop        | 377.75000 | 23.84329   |

Intrabar timestamps identify the containing 15m candle. Trade log rows include all closed position episodes and their fees, slippage, funding and sizes. Demo parity requires closed 4H decisions, execution no earlier than the next 15m opening, 8h mark-open funding, resting catastrophe stops, gap blocking, minimum discretionary order notional and reconciled portfolio leverage. This test uses candle-level executions and modeled exchange minima.

## Provenance

- Phase 1.5 commit **e77269ac15e19647cfbd2eee850e32311aede063**.
- Phase 2 preregistration SHA-256 **d8596d752f6f9db31d357ba6dcf0815013d764e549062b4979a1a80c5a8920b1**.
- Verified input manifest SHA-256 **8b6e11b809fc75ec66d812b5ff85a19f074bf0a81a796de1b0f9fd752dab95c1**.
- Full primary trade ledger SHA-256 **14c73369416e7646774b9cf0531095f84eb3bf757bf631d3d64dd6a0e3c74c10**.
- The verified 2024 inputs warm causal indicators. The last 2024 close can issue the opening directive. Trading, collateral, funding and performance begin inside the registered OOS window. The development cutoff and default loader remain intact.
