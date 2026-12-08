# crypto-quant

這是一個獨立的 Python 加密貨幣量化研究專案，使用 Binance USDⓈ-M 的 BTCUSDT、ETHUSDT。策略只使用當時已知的資料，並隔離開發與樣本外驗證資料。

**2020–2024 開發期淘汰 → 2025-01-01 至 2026-12-07 UTC 單次封印樣本外驗證（OOS）→ 24/7 模擬倉對帳 → 300 USDT 實盤試單（未開始）。**

Phase 3 已完成無金鑰行情檢查與歷史 Mock 對帳。Binance／Bybit 私有 Demo 的成交、原生止損與長時間運行仍待驗證。Phase 2 的 GO 指向模擬盤，300 USDT 的檢核數字來自回測。 [Phase 3 測試紀錄](artifacts/verification/demo_smoke_report.md) · [模擬盤操作手冊](docs/demo_operations.md)

## 唯一保留的策略 · T2_Trend4H_LO

每四小時看一次收盤。短期均線相對長期均線愈強，做多權重愈高。行情波動變大時縮小部位，趨勢弱時歸零。策略不開空單。

$$
S_t=\frac{1}{6}\sum_{(f,s)\in\{(12,36),(24,72),(48,144)\}}
\mathrm{clip}\!\left(\frac{\mathrm{EMA}_{f,t}-\mathrm{EMA}_{s,t}}{\mathrm{ATR}_{24,t}},-2,2\right).
$$

- **盤整死區與控倉**。$S_t<0.25$ 時目標為 0。符合做多條件時，單幣權重為 $S_t\min(0.50,\;0.25/\max(\sigma_t,0.15))$。$\sigma_t$ 是最近 60 根 4H 對數報酬的標準差，乘 $\sqrt{365\times6}$ 年化。兩幣合計標記總槓桿硬上限是 **1.0×**。
- **防抖與資金費率**。非零目標與目前權重差小於 **0.12** 時跳過調倉。最近 72 小時的九次已公布資金費率加總乘 $365/3$ 年化，超過 **+60%** 時目標權重減半。
- **硬止損與冷卻**。依有利價格與 **4.0×ATR24** 的距離計算追蹤止損，止損價只向上調。同幣觸發後須等 4H 分數先跌回 **0.25** 以下，才可在重新符合門檻時進場。

## 防洩漏與成交假設

開發期下載、載入和 CLI 的 UTC 截止固定在 **2024-12-31 23:59:59**。2025 年起的資料由獨立 OOS 路徑和權限開關隔離，並以 SHA-256 驗證資料、凍結程式和結果。收盤後才能形成訊號，最早從下一根 15m 開盤執行。Phase 1 的 SNR 轉折也須等右側確認 K 線收完。

永續策略回測以 **00:00、08:00、16:00 UTC** 的真實歷史資金費率結算。T2 使用 **5.5 bps 吃單費加 10 bps 滑價**，另測 **20 bps** 滑價。同根 15m 棒有多種成交可能時，止損優先。逐倉部位另做強平檢核。Phase 1 的被動限價單還需穿價 2 bps 才算成交。

Phase 2b 基準有 **89 項測試**，包含未來資料擾動前後的歷史決策與回放零差異檢驗，以及 2025 年資料的封印檢驗。現行測試另覆蓋 Demo 風控、委託規格、止損、暖機及歷史對帳。 [測試紀錄](artifacts/verification/pytest.txt)

## 開發期 2020–2024 · 12 組策略

下表列出三階段的主動策略。MDD 是最大回撤，Sharpe 以 365 個 UTC 日年化。

| 階段 | 策略 | 淨報酬 | MDD | Sharpe |
|---|---|---:|---:|---:|
| 1 | E1_FullTP | -2.668% | 4.718% | -0.2460 |
| 1 | E2_PartialBE | -2.628% | 5.397% | -0.2359 |
| 1 | E3_Fixed15R | +1.683% | 3.847% | 0.1699 |
| 1 | SNR_IntradayOnly | -20.011% | 20.673% | -1.2815 |
| 1.5 | T1_Trend1D_LS | +138.5043% | 35.4613% | 0.76586 |
| 1.5 | T1_Trend1D_LO | +181.7370% | 28.3938% | 0.96766 |
| 1.5 | T2_Trend4H_LS | +170.6899% | 21.2001% | 1.12359 |
| 1.5 | **T2_Trend4H_LO** | **+188.2671%** | **15.2649%** | **1.41064** |
| 1.5 | T3_SNR1H_Confirm | -23.0781% | 25.7663% | -1.06375 |
| 1.6 | R1_Regime_BullBear_FlatSideways | +53.4485% | 20.4277% | 0.70832 |
| 1.6 | R2_Regime_ThreeState_Full | +24.9602% | 28.1217% | 0.39202 |
| 1.6 | R3_Regime_ThreeState_LongMR | +38.2378% | 28.0683% | 0.54265 |

15m SNR 的 E1 只有 19 筆結束交易，每筆淨期望 **-1.4043 USDT**。同批進場的 E3 小幅獲利，修正版 1H SNR 仍虧損 **23.0781%**。4H 多空版的空單貢獻 **-252.00241 USDT**。三態版本都落後於 T2 純多，加入盤整均值回歸的 R2、R3 也低於盤整空手的 R1。T2 純多在 20 bps 滑價下仍有 **+169.8720%** 開發期淨報酬。 [Phase 1](artifacts/development/phase1_snr_report.md) · [Phase 1.5](artifacts/development/phase15_strategy_report.md) · [Phase 1.6](artifacts/development/phase16_regime_report.md)

## 封印 OOS · 2025-01-01 至 2026-12-07（UTC）

| 策略或基準 | 淨報酬 | MDD | Sharpe | Calmar |
|---|---:|---:|---:|---:|
| **T2_Trend4H_LO 永續** | **+19.1532%** | **15.9666%** | **0.76248** | **0.59393** |
| T2_Trend4H_LS 永續 | +7.1966% | 24.9678% | 0.31269 | 0.14652 |
| T1_Trend1D_LO 永續 | -14.0704% | 21.9537% | -0.40923 | -0.34347 |
| T2 純多 · 真實現貨 10 bps 費 | +17.7363% | 16.1766% | 0.71431 | 0.54448 |
| T2 純多 · 真實現貨 7.5 bps 費（BNB） | +18.5221% | 15.8812% | 0.74128 | 0.57822 |
| BTC 永續持有 | -53.4906% | 68.5439% | -0.64714 | -0.47683 |
| BTC／ETH 等權永續持有 | -56.6210% | 71.2836% | -0.53658 | -0.49192 |
| BTC 真實現貨持有 | -49.3666% | 67.2028% | -0.54998 | -0.44137 |
| BTC／ETH 等權真實現貨持有 | -53.0893% | 70.0668% | -0.46110 | -0.46219 |
| 曝險配對隨機 p50 | -13.5560% | 21.6252% | -0.62099 | -0.29953 |
| 曝險配對隨機 p90 | +9.8354% | 30.9321% | 0.47647 | 0.30451 |
| 曝險配對隨機 p95 | +12.3094% | 32.8786% | 0.58122 | 0.42339 |

永續純多共結束 **46 筆**，淨勝率 **23.9130%**，獲利因子 **1.76429**，每筆淨期望 **4.16375 USDT**。六項預登記門檻全過，風險調整報酬一項由 Calmar 高於 BTC 永續持有達標。滑價升至 **20 bps** 時，永續淨報酬 **+16.1009%**、MDD **17.1412%**、每筆淨期望 **3.50019 USDT**。同等滑價的兩種現貨版本為 **+14.6439%** 與 **+15.4094%**。現貨以相同永續目標在真實現貨 K 線上獨立模擬成交，資金費率為零。主表永續純多支付淨資金費 **13.56306 USDT**（1,000 USDT 本金）。 [OOS 主報告](artifacts/oos/final_oos_report.md) · [場域比較及壓力測試](artifacts/oos/oos_peak_and_arbitrary_report.md)

### 2025 年 10 月高點冷啟動

BTCUSDT 永續 15m 在 **2025-10-06 18:59:59.999 UTC** 的 10 月最高收盤價為 **125,986.00 USDT**。高點壓力場景從下一根 **19:00 UTC** 全現金起跑，另列 **2025-10-01 00:00 UTC** 固定起點。下表為 300 USDT 帳戶的淨報酬，報告也有 1,000 USDT 版本與逐月、滾動進場結果。R1 僅供診斷。

| 策略或基準 | 高點後 | 固定 10/01 |
|---|---:|---:|
| T2 純多 · 永續 | -4.5240% | -0.5173% |
| T2 純多 · 真實現貨 10 bps 費 | -5.6588% | -1.6638% |
| T2 純多 · 真實現貨 7.5 bps 費 | -5.2981% | -1.2918% |
| BTC 永續持有 | -63.8832% | -60.2145% |
| BTC 真實現貨持有 | -62.3996% | -58.4558% |
| R1 · 多空趨勢、盤整空手 | -3.6628% | +0.3800% |

### 300 USDT 模型試單檢核

| T2 永續情境 | 淨報酬 | 最低一般委託（USDT） | 最高標記總槓桿 | 清算 |
|---|---:|---:|---:|---:|
| 全 OOS · 10 bps 滑價 | +19.1532% | 35.53626 | 0.8450162× | 0 |
| 全 OOS · 20 bps 滑價 | +16.1009% | 35.48912 | 0.8451756× | 0 |
| 10 月高點後 · 20 bps 滑價 | -5.9080% | 32.47321 | 0.8958789× | 0 |
| 固定 10/01 · 20 bps 滑價 | -1.9436% | 33.84140 | 0.8451756× | 0 |

表中均符合模型的 **10 USDT** 最低名目與 **1.0×** 上限。高點情境於 20 bps 滑價下的最低標記權益為 **258.59851 USDT**。實際委託須以交易所的當期門檻和精度驗證。 [冷啟動與 300 USDT 稽核](artifacts/oos/oos_peak_and_arbitrary_report.md)

## 報告直達

- [單次 OOS 主報告](artifacts/oos/final_oos_report.md) · [冷啟動與任意日期](artifacts/oos/oos_peak_and_arbitrary_report.md) · [OOS 資料品質](artifacts/oos/oos_data_quality.md) · [OOS 指標 JSON](artifacts/oos/final_oos_metrics.json) · [T2 逐筆交易 CSV](artifacts/oos/t2_lo_oos_trades.csv)
- [Phase 1 SNR](artifacts/development/phase1_snr_report.md) · [Phase 1.5 趨勢](artifacts/development/phase15_strategy_report.md) · [Phase 1.6 三態](artifacts/development/phase16_regime_report.md) · [開發期資料品質](artifacts/verification/data_quality.md)

## 重現方式

使用 64 位元 Python 3.10 或更新版。從專案根目錄開啟 PowerShell。有已驗證的 `data/processed_oos/` 快取時，可跑包括 Phase 3 在內的完整測試。

~~~powershell
py -3 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -e ".[test]" -r requirements.txt
& $py -m pytest -q
~~~

新 clone 尚無 OOS 快取時，可用 `& $py -m pytest -q --ignore=tests/test_phase3_demo_and_parity.py` 跑 Phase 2b 的 89 項基準測試。開發期資料可從 Binance 公開端點重建。下列指令會寫出報表，請在供重現用的副本執行。

~~~powershell
& $py -m crypto_quant.cli collect
& $py -m crypto_quant.cli verify
& $py -m crypto_quant.cli research
& $py -m crypto_quant.phase15
& $py -m crypto_quant.phase16
~~~

單次 OOS 已完成，[原始收據](artifacts/oos/one_shot_receipt.json) 記錄報告及交易帳雜湊。收集與單次評估入口會拒絕重跑。已有原始 `data/raw_oos/`、`data/processed_oos/` 和 `data/processed/` 快取時，下列指令可依註冊的固定截止日重新計算 Phase 2b，將報表印到終端機。

~~~powershell
@'
from crypto_quant.config import load_settings
from crypto_quant.oos_protocol import authorize
from crypto_quant.oos_replay import load_warmup
from crypto_quant.oos_stress import Study, calculate, peak_close, verified_snapshot
from crypto_quant.oos_stress_report import render

lock = authorize(True)
market, original, provenance = verified_snapshot(lock, lock.end)
study = Study(lock, market, load_warmup(), load_settings())
result = calculate(study, original, provenance, peak_close(market["BTCUSDT"]["15m"]))
print(render(result))
'@ | & $py -X utf8 -
~~~

無金鑰公開行情檢查可執行 `.\scripts\run.ps1 demo-once`。 [Phase 3 操作手冊](docs/demo_operations.md)
