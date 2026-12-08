# Phase 1.5 trend and confirmed-SNR development report

## Decision

**GO.** Advance **T2_Trend4H_LO** for a frozen one-shot 2025–2026 OOS preregistration. Use its fixed trading rules as the primary test before adding any ML overlay.

T2_Trend4H_LO returned **188.2671%** net, with Sharpe **1.41064**, MDD **15.2649%** and PF **2.47166** across 119 closed positions. T2_Trend4H_LO was the Sharpe-ranked trend reference for the 100-seed control, whose p90 net return was 95.0961%.

Repaired hourly SNR closed 79 positions and returned -23.0781%. Net expectancy was -2.92128 USDT per position with PF 0.53740.

## Material Passport

- Executed on the verified Binance USDⓈ-M BTCUSDT and ETHUSDT inputs for UTC 2020-01-01 through 2024-12-31. The 2025+ window remained sealed. The sole market inputs were the Phase 1 processed 15m, 1H, 4H and funding Parquet files.
- Processed input manifest SHA-256 **42b8119b8c2dc302ecab3e310fbaa1439ee82d9baf8bd1b92e10f6c8486dbfa8**.
- Phase 1 configuration SHA-256 **178c01ba181f25cb1ea68a22364b7caa08984edfe8c4b5222e9ca95b5256ac67**.
- Reproduce with **python -m crypto_quant.phase15** in the repository virtual environment. Phase 1 performance is replayed from the same inputs for cumulative DSR.

## Main performance

| Run              | Net return   | Gross return   | CAGR     | MDD      | Recovery days   | Days underwater   | Sharpe 365d   | Sortino   | Calmar   |
|------------------|--------------|----------------|----------|----------|-----------------|-------------------|---------------|-----------|----------|
| B0_BTC_Perp      | 527.1517%    | 795.6517%      | 44.3112% | 79.2957% | 734.63542       | 1309.35417        | 0.89687       | 1.30279   | 0.55881  |
| B1_EW_Perp       | 758.8226%    | 1240.3612%     | 53.6654% | 80.6153% | —               | 1147.40625        | 0.95584       | 1.37046   | 0.66570  |
| B0_BTC_Spot      | 1199.9006%   | 1200.0005%     | 66.9314% | 77.2723% | 469.70833       | 846.03125         | 1.11964       | 1.63978   | 0.86618  |
| B1_EW_Spot       | 1840.7018%   | 1840.8017%     | 80.8464% | 80.0127% | —               | 1147.40625        | 1.16868       | 1.68878   | 1.01042  |
| T1_Trend1D_LS    | 138.5043%    | 200.9743%      | 18.9643% | 35.4613% | 127.69792       | 619.85417         | 0.76586       | 1.15395   | 0.53479  |
| T1_Trend1D_LO    | 181.7370%    | 243.9428%      | 22.9901% | 28.3938% | 216.20833       | 901.70833         | 0.96766       | 1.46645   | 0.80969  |
| T2_Trend4H_LS    | 170.6899%    | 229.6901%      | 22.0112% | 21.2001% | —               | 301.37500         | 1.12359       | 2.06936   | 1.03826  |
| T2_Trend4H_LO    | 188.2671%    | 235.9844%      | 23.5544% | 15.2649% | —               | 301.37500         | 1.41064       | 2.56434   | 1.54305  |
| T3_SNR1H_Confirm | -23.0781%    | -9.3468%       | -5.1068% | 25.7663% | —               | 1738.14583        | -1.06375      | -1.39858  | -0.19820 |
| Random p50       | 36.5934%     | 57.6509%       | 6.4281%  | 28.7496% | 362.89583       | 1142.44792        | 0.48014       | 0.70507   | 0.23117  |
| Random p90       | 95.0961%     | 125.4415%      | 14.2842% | 40.7512% | 755.89583       | 1410.82292        | 0.92302       | 1.48418   | 0.63391  |
| Random p95       | 116.5890%    | 145.5915%      | 16.6954% | 46.0863% | 871.97917       | 1453.48958        | 1.09420       | 1.72771   | 0.97873  |

| Run              | Closed    | Net win rate   | Payoff   | Exp. R   | Exp. USDT   | PF      | Avg long   | Avg short   | Annual turnover   |
|------------------|-----------|----------------|----------|----------|-------------|---------|------------|-------------|-------------------|
| B0_BTC_Perp      | 1         | 100.0000%      | —        | —        | 5271.51679  | ∞       | 99.9505%   | 0.0000%     | 65.7377%          |
| B1_EW_Perp       | 2         | 100.0000%      | —        | —        | 3794.11295  | ∞       | 99.8839%   | 0.0000%     | 51.7278%          |
| B0_BTC_Spot      | 1         | 100.0000%      | —        | —        | 11999.00612 | ∞       | 100.0000%  | 0.0000%     | 3.9594%           |
| B1_EW_Spot       | 2         | 100.0000%      | —        | —        | 9203.50920  | ∞       | 100.0000%  | 0.0000%     | 1.9602%           |
| T1_Trend1D_LS    | 69        | 42.0290%       | 2.06006  | 0.21184  | 20.07309    | 1.49354 | 22.6336%   | 7.7223%     | 1125.2921%        |
| T1_Trend1D_LO    | 41        | 51.2195%       | 1.99322  | 0.47707  | 44.32609    | 2.09289 | 22.6336%   | 0.0000%     | 742.4696%         |
| T2_Trend4H_LS    | 222       | 26.5766%       | 4.74040  | 0.03050  | 7.68874     | 1.71585 | 12.8580%   | 6.1424%     | 2067.5823%        |
| T2_Trend4H_LO    | 119       | 31.0924%       | 5.47773  | 0.21401  | 15.82076    | 2.47166 | 12.8580%   | 0.0000%     | 1305.8488%        |
| T3_SNR1H_Confirm | 79        | 34.1772%       | 1.03499  | -0.34433 | -2.92128    | 0.53740 | 0.8596%    | 0.6749%     | 1875.9018%        |
| Random p50       | 119.00000 | 48.7395%       | 1.35863  | —        | 3.07507     | 1.33939 | 13.0252%   | 0.0000%     | 1021.2732%        |
| Random p90       | 119.00000 | 54.6218%       | 1.84929  | —        | 7.99127     | 1.81721 | 13.1602%   | 0.0000%     | 1033.9440%        |
| Random p95       | 119.00000 | 56.3025%       | 1.96721  | —        | 9.79739     | 2.13978 | 13.1821%   | 0.0000%     | 1037.1036%        |

Gross equity keeps actual quantities and adds back funding and execution effects. MDD is marked every 15 minutes. Recovery measures days from the deepest trough back to its preceding peak. Days underwater run from that peak to recovery or to the end of development if unrecovered. Sharpe and Sortino use UTC daily returns and 365-day annualization. Exposure averages include cash periods. Two-way annual turnover is executed notional divided by average 15m equity and elapsed years. Net wins are strictly positive after costs. Payoff divides the average net USDT win by the absolute average net USDT loss. Resizes and partial exits stay in their originating episode. R uses stop risk committed on entries and subsequent additions. Passive and random controls have no strategy stop-risk denominator.

## Cost and funding attribution

| Run                      | Price PnL   | Taker / spot fees   | Slippage   | Net funding   | Insurance   | Net PnL     |
|--------------------------|-------------|---------------------|------------|---------------|-------------|-------------|
| B0_BTC_Perp · all        | 7956.51736  | 5.46175             | 4.96722    | -2674.57159   | 0           | 5271.51679  |
| B0_BTC_Perp · long       | 7956.51736  | 5.46175             | 4.96722    | -2674.57159   | 0           | 5271.51679  |
| B0_BTC_Perp · short      | 0           | 0                   | 0          | 0             | 0           | 0           |
| B1_EW_Perp · all         | 12403.61207 | 7.90643             | 7.19077    | -4800.28896   | 0           | 7588.22591  |
| B1_EW_Perp · long        | 12403.61207 | 7.90643             | 7.19077    | -4800.28896   | 0           | 7588.22591  |
| B1_EW_Perp · short       | 0           | 0                   | 0          | 0             | 0           | 0           |
| B0_BTC_Spot · all        | 12000.00512 | 0.99900             | 0.00000    | 0.00000       | 0.00000     | 11999.00612 |
| B0_BTC_Spot · long       | 12000.00512 | 0.99900             | 0.00000    | 0.00000       | 0.00000     | 11999.00612 |
| B0_BTC_Spot · short      | 0           | 0                   | 0          | 0             | 0           | 0           |
| B1_EW_Spot · all         | 18408.01741 | 0.99900             | 0.00000    | 0.00000       | 0.00000     | 18407.01841 |
| B1_EW_Spot · long        | 18408.01741 | 0.99900             | 0.00000    | 0.00000       | 0.00000     | 18407.01841 |
| B1_EW_Spot · short       | 0           | 0                   | 0          | 0             | 0           | 0           |
| T1_Trend1D_LS · all      | 2009.74314  | 61.08695            | 111.06918  | -452.54366    | 0.00000     | 1385.04335  |
| T1_Trend1D_LS · long     | 2252.36809  | 39.86921            | 72.49172   | -473.61865    | 0.00000     | 1666.38851  |
| T1_Trend1D_LS · short    | -242.62495  | 21.21774            | 38.57746   | 21.07499      | 0.00000     | -281.34516  |
| T1_Trend1D_LO · all      | 2439.42767  | 41.15945            | 74.83780   | -506.06081    | 0.00000     | 1817.36961  |
| T1_Trend1D_LO · long     | 2439.42767  | 41.15945            | 74.83780   | -506.06081    | 0.00000     | 1817.36961  |
| T1_Trend1D_LO · short    | 0           | 0                   | 0          | 0             | 0           | 0           |
| T2_Trend4H_LS · all      | 2296.90124  | 116.80825           | 212.38094  | -260.81283    | 0.00000     | 1706.89921  |
| T2_Trend4H_LS · long     | 2453.71694  | 73.28995            | 133.25691  | -288.26845    | 0.00000     | 1958.90162  |
| T2_Trend4H_LS · short    | -156.81570  | 43.51830            | 79.12403   | 27.45562      | 0.00000     | -252.00241  |
| T2_Trend4H_LO · all      | 2359.84441  | 70.89120            | 128.89545  | -277.38724    | 0.00000     | 1882.67052  |
| T2_Trend4H_LO · long     | 2359.84441  | 70.89120            | 128.89545  | -277.38724    | 0.00000     | 1882.67052  |
| T2_Trend4H_LO · short    | 0           | 0                   | 0          | 0             | 0           | 0           |
| T3_SNR1H_Confirm · all   | -93.46777   | 47.58254            | 86.51362   | -3.21692      | 0.00000     | -230.78086  |
| T3_SNR1H_Confirm · long  | -87.88858   | 25.08266            | 45.60475   | -4.22891      | 0.00000     | -162.80490  |
| T3_SNR1H_Confirm · short | -5.57919    | 22.49988            | 40.90887   | 1.01199       | 0.00000     | -67.97596   |

Fees and slippage are positive costs. Funding and price PnL are signed. Perpetual benchmarks replay Phase 1 assumptions, including 5 bps slippage and a 1% initial funding reserve. B1 is equal-weight at entry and drifts thereafter. Spot benchmarks are proxies using the traded perpetual price path, zero funding and a 10 bps entry fee, with a fee-free terminal valuation. A separate spot execution or basis series was unavailable within the specified inputs.

### Funding guard counterfactual

| Trend         | Guard funding   | No guard funding   | Funding saved   | Guard net PnL   | No guard net PnL   | Change in net PnL   |
|---------------|-----------------|--------------------|-----------------|-----------------|--------------------|---------------------|
| T1_Trend1D_LS | -452.54366      | -533.71922         | 81.17556        | 1385.04335      | 1061.02602         | 324.01733           |
| T1_Trend1D_LO | -506.06081      | -584.63902         | 78.57820        | 1817.36961      | 1434.61909         | 382.75052           |
| T2_Trend4H_LS | -260.81283      | -315.74277         | 54.92994        | 1706.89921      | 1741.86473         | -34.96552           |
| T2_Trend4H_LO | -277.38724      | -333.82670         | 56.43945        | 1882.67052      | 1967.96974         | -85.29922           |

Raw BTC perpetual net funding was **-2674.57159 USDT**. The guard-on/off comparison measures the change within each fixed rule. Buy-and-hold funding also reflects different time in market, direction and position size.

## Calendar-year results

Returns and drawdowns use marked equity. Episode statistics and side PnL use closing year. Positions spanning year-end can contribute marked return in both years.

### 2020

| Run              | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Exp. USDT   | Closed long PnL   | Closed shorts   | Closed short PnL   | Closed short funding   |
|------------------|--------------|----------------|----------|---------------|----------|-------------|-------------------|-----------------|--------------------|------------------------|
| B0_BTC_Perp      | 235.9976%    | 264.1117%      | 63.8761% | 2.01316       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Perp       | 283.4276%    | 329.1317%      | 67.3434% | 2.02391       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B0_BTC_Spot      | 302.2956%    | 302.3955%      | 64.1972% | 2.24082       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Spot       | 386.3296%    | 386.4295%      | 67.4811% | 2.28904       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| T1_Trend1D_LS    | 73.4806%     | 84.1716%       | 15.4845% | 2.00306       | 9        | 14.84943    | 166.31578         | 1               | -32.67093          | -1.03203               |
| T1_Trend1D_LO    | 79.3398%     | 90.2586%       | 15.0577% | 2.12281       | 8        | 21.49162    | 171.93299         | 0               | 0                  | 0                      |
| T2_Trend4H_LS    | 70.4674%     | 82.7589%       | 13.8376% | 2.16751       | 39       | 13.13641    | 420.12353         | 9               | 92.19632           | 2.25057                |
| T2_Trend4H_LO    | 57.3590%     | 68.5610%       | 10.7274% | 2.35975       | 30       | 13.20092    | 396.02772         | 0               | 0                  | 0                      |
| T3_SNR1H_Confirm | -2.7334%     | -1.1246%       | 6.3210%  | -0.54103      | 12       | -2.27779    | -7.68062          | 4               | -19.65289          | -0.20641               |

### 2021

| Run              | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Exp. USDT   | Closed long PnL   | Closed shorts   | Closed short PnL   | Closed short funding   |
|------------------|--------------|----------------|----------|---------------|----------|-------------|-------------------|-----------------|--------------------|------------------------|
| B0_BTC_Perp      | 17.3833%     | 57.6804%       | 56.8382% | 0.60100       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Perp       | 151.4963%    | 200.2127%      | 58.7275% | 1.44143       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B0_BTC_Spot      | 59.6127%     | 59.5979%       | 54.8912% | 0.97990       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Spot       | 258.4246%    | 258.3716%      | 58.2354% | 1.80441       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| T1_Trend1D_LS    | 15.4503%     | 24.0656%       | 16.8821% | 0.65078       | 13       | 67.52637    | 1102.55650        | 5               | -224.71367         | 3.66740                |
| T1_Trend1D_LO    | 29.0069%     | 37.0042%       | 13.2386% | 1.09790       | 8        | 142.70923   | 1141.67385        | 0               | 0                  | 0                      |
| T2_Trend4H_LS    | 21.2447%     | 25.7106%       | 8.7253%  | 1.29706       | 33       | 16.37551    | 635.27194         | 16              | -94.88001          | 5.36855                |
| T2_Trend4H_LO    | 26.3238%     | 30.0415%       | 6.2817%  | 1.75472       | 17       | 34.81122    | 591.79080         | 0               | 0                  | 0                      |
| T3_SNR1H_Confirm | -6.0213%     | -4.3087%       | 7.3835%  | -1.50905      | 12       | -4.88063    | -44.01281         | 6               | -14.55478          | 0.51692                |

### 2022 bear market

| Run              | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Exp. USDT   | Closed long PnL   | Closed shorts   | Closed short PnL   | Closed short funding   |
|------------------|--------------|----------------|----------|---------------|----------|-------------|-------------------|-----------------|--------------------|------------------------|
| B0_BTC_Perp      | -65.6801%    | -43.2399%      | 68.5203% | -1.34748      | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Perp       | -67.2335%    | -49.3798%      | 74.6095% | -0.97778      | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B0_BTC_Spot      | -64.2125%    | -64.2025%      | 67.4847% | -1.28445      | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Spot       | -66.8636%    | -66.8597%      | 74.2578% | -0.95800      | 0        | —           | 0                 | 0               | 0                  | 0                      |
| T1_Trend1D_LS    | 15.0330%     | 14.0962%       | 24.0207% | 0.70602       | 13       | 22.49520    | -342.05971        | 9               | 634.49725          | 9.49509                |
| T1_Trend1D_LO    | -14.5151%    | -12.3517%      | 17.6848% | -1.62191      | 4        | -83.95546   | -335.82184        | 0               | 0                  | 0                      |
| T2_Trend4H_LS    | -4.0244%     | -0.6939%       | 16.1822% | -0.17447      | 48       | -1.43214    | -164.60558        | 28              | 95.86280           | 3.21335                |
| T2_Trend4H_LO    | -7.3626%     | -5.0566%       | 12.4634% | -0.74893      | 20       | -7.31779    | -146.35575        | 0               | 0                  | 0                      |
| T3_SNR1H_Confirm | 2.9547%      | 6.6304%        | 5.4524%  | 0.53963       | 21       | 1.28614     | 0.05589           | 19              | 26.95303           | 0.36839                |

T2_Trend4H_LO returned -7.3626% with 12.4634% MDD against -65.6801% and 68.5203% for BTC perpetual. Its 0 closed shorts contributed 0 USDT net.

### 2023

| Run              | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Exp. USDT   | Closed long PnL   | Closed shorts   | Closed short PnL   | Closed short funding   |
|------------------|--------------|----------------|----------|---------------|----------|-------------|-------------------|-----------------|--------------------|------------------------|
| B0_BTC_Perp      | 136.4640%    | 62.6183%       | 22.3216% | 2.16781       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Perp       | 87.4526%     | 48.5819%       | 27.4858% | 1.62348       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B0_BTC_Spot      | 155.8654%    | 155.7977%      | 22.0675% | 2.34669       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| B1_EW_Spot       | 103.8561%    | 103.8382%      | 27.5165% | 1.80937       | 0        | —           | 0                 | 0               | 0                  | 0                      |
| T1_Trend1D_LS    | -8.9880%     | -2.6377%       | 35.3056% | -0.23854      | 16       | -34.31845   | -63.99497         | 8               | -485.10022         | 2.51217                |
| T1_Trend1D_LO    | 15.6291%     | 18.7035%       | 17.8559% | 0.71458       | 8        | -7.98841    | -63.90725         | 0               | 0                  | 0                      |
| T2_Trend4H_LS    | 19.9470%     | 22.4646%       | 13.2402% | 1.15154       | 47       | 8.41188     | 493.73105         | 23              | -98.37281          | 5.70952                |
| T2_Trend4H_LO    | 25.2637%     | 26.6233%       | 9.8363%  | 1.47644       | 24       | 19.38422    | 465.22128         | 0               | 0                  | 0                      |
| T3_SNR1H_Confirm | -5.8370%     | -2.8887%       | 8.9246%  | -1.52802      | 12       | -4.57770    | -27.82150         | 3               | -27.11088          | 0.19172                |

### 2024

| Run              | Net return   | Gross return   | MDD      | Sharpe 365d   | Closed   | Exp. USDT   | Closed long PnL   | Closed shorts   | Closed short PnL   | Closed short funding   |
|------------------|--------------|----------------|----------|---------------|----------|-------------|-------------------|-----------------|--------------------|------------------------|
| B0_BTC_Perp      | 95.9384%     | 69.0109%       | 35.3768% | 1.52632       | 1        | 5271.51679  | 5271.51679        | 0               | 0                  | 0                      |
| B1_EW_Perp       | 44.9998%     | 38.3289%       | 45.5813% | 0.91898       | 2        | 3794.11295  | 7588.22591        | 0               | 0                  | 0                      |
| B0_BTC_Spot      | 121.0826%    | 121.0621%      | 32.5349% | 1.75240       | 1        | 11999.00612 | 11999.00612       | 0               | 0                  | 0                      |
| B1_EW_Spot       | 64.8165%     | 64.8110%       | 43.0174% | 1.13522       | 2        | 9203.50920  | 18407.01841       | 0               | 0                  | 0                      |
| T1_Trend1D_LS    | 13.7442%     | 18.5751%       | 31.0248% | 0.57360       | 18       | 35.01185    | 803.57090         | 5               | -173.35760         | 6.43237                |
| T1_Trend1D_LO    | 23.1963%     | 26.8238%       | 25.2930% | 0.90054       | 13       | 69.49937    | 903.49186         | 0               | 0                  | 0                      |
| T2_Trend4H_LS    | 13.7674%     | 17.9964%       | 21.2001% | 0.75041       | 55       | 5.95585     | 574.38068         | 27              | -246.80872         | 10.91364               |
| T2_Trend4H_LO    | 24.9703%     | 27.4975%       | 15.2649% | 1.34110       | 28       | 20.57095    | 575.98648         | 0               | 0                  | 0                      |
| T3_SNR1H_Confirm | -13.1979%    | -7.4723%       | 16.2290% | -2.64144      | 22       | -5.31620    | -83.34587         | 6               | -33.61043          | 0.14137                |

## Random timing and direction

**T2_Trend4H_LO** is the trend reference by baseline Sharpe, using net return as the tie-breaker. Each of 100 schedules preserves observed episode lengths, mean signed weights and long/short counts within symbol. Episodes are permuted and idle calendar intervals are randomized. Long-only references produce long-only schedules. The schedules are fixed before prices at randomized dates are replayed. Episodes use assigned time exits and share the execution, margin and funding ledger. The null is conditional on observed episode characteristics. Exposure drift and execution constraints can change the realized holding and exposure match.

| Run           | Net return   | Sharpe 365d   | Avg long   | Avg short   | Mean hold h   | Closed    |
|---------------|--------------|---------------|------------|-------------|---------------|-----------|
| T2_Trend4H_LO | 188.2671%    | 1.41064       | 12.8580%   | 0.0000%     | 175.91387     | 119       |
| Random p50    | 36.5934%     | 0.48014       | 13.0252%   | 0.0000%     | 175.91387     | 119.00000 |
| Random p90    | 95.0961%     | 0.92302       | 13.1602%   | 0.0000%     | 175.91387     | 119.00000 |
| Random p95    | 116.5890%    | 1.09420       | 13.1821%   | 0.0000%     | 175.91387     | 119.00000 |

Plus-one upper-tail Monte Carlo fraction **0.02970**. Percentiles use nearest ranks. Recovery time percentiles use 46 seeds whose deepest drawdown recovered. All five variants are compared with the same p90 return, with exposure matching to the selected trend run.

## Slippage stress and 300 USDT pilot

| Run                                   | Net return   | Sharpe 365d   | MDD      | PF      | Exp. USDT   | Closed   | Min order USDT   | Small orders skipped   | Max marked gross   | Cap exits   | Liquidations   |
|---------------------------------------|--------------|---------------|----------|---------|-------------|----------|------------------|------------------------|--------------------|-------------|----------------|
| T1_Trend1D_LS · 5 bps                 | 156.9411%    | 0.81464       | 34.9967% | 1.57632 | 22.74508    | 69       | 67.25707         | 0                      | 0.9999213×         | 4           | 0              |
| T1_Trend1D_LS · 10 bps                | 138.5043%    | 0.76586       | 35.4613% | 1.49354 | 20.07309    | 69       | 67.22343         | 0                      | 0.9999141×         | 4           | 0              |
| T1_Trend1D_LS · 20 bps                | 132.4602%    | 0.74562       | 36.3729% | 1.48498 | 19.47944    | 68       | 67.15614         | 0                      | 0.9999765×         | 3           | 0              |
| T1_Trend1D_LS · 300 USDT at 10 bps    | 138.5043%    | 0.76586       | 35.4613% | 1.49354 | 6.02193     | 69       | 20.16703         | 0                      | 0.9999141×         | 4           | 0              |
| T1_Trend1D_LO · 5 bps                 | 200.7419%    | 1.01178       | 25.9746% | 2.29977 | 48.96145    | 41       | 113.49373        | 0                      | 0.9999213×         | 4           | 0              |
| T1_Trend1D_LO · 10 bps                | 181.7370%    | 0.96766       | 28.3938% | 2.09289 | 44.32609    | 41       | 113.30806        | 0                      | 0.9999141×         | 4           | 0              |
| T1_Trend1D_LO · 20 bps                | 179.6897%    | 0.95858       | 29.0965% | 2.12886 | 44.92242    | 40       | 112.93678        | 0                      | 0.9999765×         | 3           | 0              |
| T1_Trend1D_LO · 300 USDT at 10 bps    | 181.7370%    | 0.96766       | 28.3938% | 2.09289 | 13.29783    | 41       | 33.99242         | 0                      | 0.9999141×         | 4           | 0              |
| T2_Trend4H_LS · 5 bps                 | 184.8811%    | 1.17774       | 20.4509% | 1.77518 | 8.32798     | 222      | 126.38205        | 0                      | 0.9465645×         | 0           | 0              |
| T2_Trend4H_LS · 10 bps                | 170.6899%    | 1.12359       | 21.2001% | 1.71585 | 7.68874     | 222      | 126.41945        | 0                      | 0.9469702×         | 0           | 0              |
| T2_Trend4H_LS · 20 bps                | 144.3854%    | 1.01563       | 22.6780% | 1.60697 | 6.50385     | 222      | 126.49418        | 0                      | 0.9477828×         | 0           | 0              |
| T2_Trend4H_LS · 300 USDT at 10 bps    | 170.6899%    | 1.12359       | 21.2001% | 1.71585 | 2.30662     | 222      | 37.92584         | 0                      | 0.9469702×         | 0           | 0              |
| T2_Trend4H_LO · 5 bps                 | 197.9262%    | 1.45409       | 14.8032% | 2.56191 | 16.63246    | 119      | 126.38205        | 0                      | 0.9465645×         | 0           | 0              |
| T2_Trend4H_LO · 10 bps                | 188.2671%    | 1.41064       | 15.2649% | 2.47166 | 15.82076    | 119      | 126.41945        | 0                      | 0.9469702×         | 0           | 0              |
| T2_Trend4H_LO · 20 bps                | 169.8720%    | 1.32399       | 16.1811% | 2.30580 | 14.27496    | 119      | 126.49418        | 0                      | 0.9477828×         | 0           | 0              |
| T2_Trend4H_LO · 300 USDT at 10 bps    | 188.2671%    | 1.41064       | 15.2649% | 2.47166 | 4.74623     | 119      | 37.92584         | 0                      | 0.9469702×         | 0           | 0              |
| T3_SNR1H_Confirm · 5 bps              | -19.6836%    | -0.93370      | 22.5922% | 0.58091 | -2.49159    | 79       | 97.99466         | 0                      | 0.9995542×         | 0           | 0              |
| T3_SNR1H_Confirm · 10 bps             | -23.0781%    | -1.06375      | 25.7663% | 0.53740 | -2.92128    | 79       | 104.41045        | 0                      | 0.9990986×         | 0           | 0              |
| T3_SNR1H_Confirm · 20 bps             | -28.2927%    | -1.31333      | 30.9414% | 0.46335 | -3.58136    | 79       | 114.58968        | 0                      | 0.9981006×         | 0           | 0              |
| T3_SNR1H_Confirm · 300 USDT at 10 bps | -23.0781%    | -1.06375      | 25.7663% | 0.53740 | -0.87638    | 79       | 31.32314         | 0                      | 0.9990986×         | 0           | 0              |

Minimum executed notional covers entries, resizes and discretionary TP1 orders. Protective and flattening reduce-only exits can close residual dust. The pilot uses continuous quantities and the prescribed 10 USDT floor.

## Bootstrap and deflated Sharpe

The 95% percentile intervals use 2,000 circular draws of 14-day UTC return blocks with matching exit-day episode totals. DSR uses daily Sharpe dispersion around the zero-skill null and adjusts for skew, kurtosis and the listed nominal trial counts. Benchmarks, randomized schedules, funding counterfactuals and stress tests are diagnostics outside the selection count.

| Run              | Metric      | Lower 95%   | Upper 95%   | Valid   |
|------------------|-------------|-------------|-------------|---------|
| T1_Trend1D_LS    | Net return  | -30.0547%   | 880.3393%   | 2000    |
| T1_Trend1D_LS    | Sharpe 365d | -0.15509    | 1.69766     | 2000    |
| T1_Trend1D_LS    | Exp. R      | -0.08553    | 0.58681     | 2000    |
| T1_Trend1D_LS    | Exp. USDT   | -10.68024   | 55.02970    | 2000    |
| T1_Trend1D_LO    | Net return  | -7.3784%    | 803.5169%   | 2000    |
| T1_Trend1D_LO    | Sharpe 365d | 0.05718     | 1.89227     | 2000    |
| T1_Trend1D_LO    | Exp. R      | 0.04261     | 1.06942     | 2000    |
| T1_Trend1D_LO    | Exp. USDT   | -1.38715    | 100.03170   | 2000    |
| T2_Trend4H_LS    | Net return  | 20.5410%    | 577.9920%   | 2000    |
| T2_Trend4H_LS    | Sharpe 365d | 0.29390     | 1.93534     | 2000    |
| T2_Trend4H_LS    | Exp. R      | -0.16831    | 0.27731     | 2000    |
| T2_Trend4H_LS    | Exp. USDT   | -0.48228    | 17.88370    | 2000    |
| T2_Trend4H_LO    | Net return  | 34.8073%    | 584.4665%   | 2000    |
| T2_Trend4H_LO    | Sharpe 365d | 0.48603     | 2.26932     | 2000    |
| T2_Trend4H_LO    | Exp. R      | -0.10986    | 0.66010     | 2000    |
| T2_Trend4H_LO    | Exp. USDT   | 2.16159     | 32.82485    | 2000    |
| T3_SNR1H_Confirm | Net return  | -36.9275%   | -6.0366%    | 2000    |
| T3_SNR1H_Confirm | Sharpe 365d | -1.95308    | -0.23069    | 2000    |
| T3_SNR1H_Confirm | Exp. R      | -0.61151    | -0.06197    | 2000    |
| T3_SNR1H_Confirm | Exp. USDT   | -5.09331    | -0.57386    | 2000    |

Daily Sharpe hurdles are **0.0341318** for Phase 1 (N=4), **0.0612710** for Phase 1.5 (N=5) and **0.0765883** cumulatively (N=9).

| Run              | Phase 1 DSR   | Phase 1.5 DSR   | Cumulative DSR   |
|------------------|---------------|-----------------|------------------|
| E1_FullTP        | 0.02362       | —               | 0.00008          |
| E2_PartialBE     | 0.02553       | —               | 0.00009          |
| E3_Fixed15R      | 0.13744       | —               | 0.00170          |
| SNR_IntradayOnly | 0.00001       | —               | 0.00000          |
| T1_Trend1D_LS    | —             | 0.18238         | 0.05918          |
| T1_Trend1D_LO    | —             | 0.32531         | 0.13436          |
| T2_Trend4H_LS    | —             | 0.45448         | 0.20429          |
| T2_Trend4H_LO    | —             | 0.71757         | 0.44983          |
| T3_SNR1H_Confirm | —             | 0.00000         | 0.00000          |

## Development gates

| Run              | PF ≥ 1.35   | Sharpe ≥ 1.20   | MDD ≤ 25%   | Beats Random p90   | Survives 20 bps   | 4 positive years or 2022 defense   | Positive years   | 2022 defense   |
|------------------|-------------|-----------------|-------------|--------------------|-------------------|------------------------------------|------------------|----------------|
| T1_Trend1D_LS    | Pass        | Fail            | Fail        | Pass               | Pass              | Pass                               | 4                | Yes            |
| T1_Trend1D_LO    | Pass        | Fail            | Fail        | Pass               | Pass              | Fail                               | 3                | No             |
| T2_Trend4H_LS    | Pass        | Fail            | Pass        | Pass               | Pass              | Pass                               | 4                | No             |
| T2_Trend4H_LO    | Pass        | Pass            | Pass        | Pass               | Pass              | Pass                               | 4                | No             |
| T3_SNR1H_Confirm | Fail        | Fail            | Fail        | Fail               | Fail              | Pass                               | 1                | Yes            |

The 20 bps gate requires positive post-cost return and expectancy. The bear-defense alternative requires nonnegative 2022 net return and 2022 MDD at or below 25%. Positive years use net USDT expectancy across episodes closed in that year. Parameters were fixed before the comparison.

## Causal and execution conventions

- Both 1D inputs contain 1,827 complete UTC days. A day requires all 96 trade candles. Phase 1's missing 15m mark bars block execution. Orders can act from the 15m open after the last closed signal bar. EMA warm-up and rolling statistics use development candles only.
- T1 excludes the current day from Donchian channels. Its funding guard blocks new positions at +60% / −40% and halves existing weights beyond +80% / −60%. T2 halves both new and existing weights at its +60% / −40% thresholds. A stopped T2 direction stays blocked until a later closed score falls under the same-direction 0.25 boundary.
- Trend stops initialize at the fill reference plus or minus the configured ATR distance, then ratchet using post-entry closed candles. T1 uses its deadband for existing positions. T2 applies it to entries and same-side resizes. Zero targets flatten, and reversals reduce before adding.
- Hourly SNR retains Phase 1's 1.2 ATR impulse and 0.05 ATR breakout. A BOS starts a fresh watchlist. The first wick overlap after the two exempt bars consumes the watched zone. The nearest valid zone to the rejection close wins. The nearest outer confirmed 1H swing or zone edge anchors the stop with the inherited 0.5 ATR buffer. Both the rejection and the slippage-adjusted entry must have 1.2–4.5 ATR of risk. The latest closed 4H close, EMA50 and EMA200 must align with the trade direction, with the corresponding closed 24-hour funding gate at +60% / −40%.
- Hourly SNR takes half at 1.5R, moves the runner stop by 12 bps and trails it using the last closed hourly ATR and completed 15m extremes. An overlapping original stop wins before TP1. A TP1 candle that also reaches the new runner stop exits the runner there. The time stop is 96 hours.
- Funding settles on carry-in quantities at 00:00, 08:00 and 16:00 UTC using mark-open notional. Isolated margin uses mark prices and a 0.5% maintenance fraction. An opening maintenance breach takes liquidation precedence. Intrabar stops precede favorable exits. Admission reserves 1× collateral, execution friction and headroom through protective stops. Marked leverage is checked after opening and closing actions. Gaps can require immediate deleveraging. Bar data does not resolve tick-level leverage.

### Hourly SNR funnel

| Symbol   | strong bos   | bos with zone   | zone retests   | structure outside atr bounds   | confirmed entries   |
|----------|--------------|-----------------|----------------|--------------------------------|---------------------|
| BTCUSDT  | 1,326        | 1,017           | 677            | 11                             | 45                  |
| ETHUSDT  | 1,383        | 1,089           | 751            | 16                             | 35                  |

The companion pytest transcript records the full Phase 1 and 1.5 test run.
