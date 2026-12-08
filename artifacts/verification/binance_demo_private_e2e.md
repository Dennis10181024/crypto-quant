# Phase 3.1d｜Binance Demo 私有執行驗證

**結果：7／7 通過。** 測試商品為 Binance USDⓈ-M Demo `ETHUSDT`，使用虛擬餘額。完整通過的測試發生於 **2026-12-08 15:03 UTC**，成交量 0.016 ETH。私有請求觀察到的主機為 `demo-fapi.binance.com`。以 adapter 的傳輸入口檢查正式站下單路徑時，呼叫在發送前即被拒絕。正式站請求限於免驗證的公開 `exchangeInfo` 規格讀取。

| 步驟 | 觀測 UTC（2026-12-08） | 實測證據 |
|---|---|---|
| 1. 啟動與檢查 | 15:03:06.411 | BTCUSDT、ETHUSDT 均已逐倉 1×，帳戶為單向模式。0 持倉、0 Algo 掛單、0 一般掛單。餘額 **4,999.90388397 USDT**。Demo 與正式站 overlay 對 ETHUSDT 均為數量步長 `0.001` ETH、價格跳動 `0.01` USDT、最低名目金額 `20` USDT。 |
| 2. 市價開倉 | 15:03:08.967 交易所成交時間 | 買入 **0.016 ETH**，下單參考賣價 **1,416.91**，成交價 **1,414.21**，成交名目 **22.62736 USDT**，費用 **0.00905094 USDT**，有效交易所訂單 ID。成交後持倉為 **0.016 ETH**，進場價 **1,414.21**，標記價格 **1,414.93057495**，再次查核逐倉 1×。 |
| 3. 原生止損 | 15:03:08.380 | `SELL STOP_MARKET`、`CONTRACT_PRICE`、`reduceOnly=true`，數量 **0.016 ETH**、觸發價 **1,272.68**。透過 `fapiPrivateGetOpenAlgoOrders` 讀回的 `Stop` 與送出資料完全相等。 |
| 4. 止損替換 | 15:03:08.935 | 舊單有效時，第二張止損以 **1,286.82** 成功掛入。兩張 `reduceOnly` Algo 止損曾同時有效，沒有拒單碼，未觸發 `-4118` 備援。確認新單後撤銷舊單，再次讀回只剩一張與新 `Stop` 完全相符的止損。 |
| 5. 查詢已撤 Algo 單 | 15:03:09.007 | `stop_fill(stop1)` 經 `fapiPrivateGetAlgoOrder` 查詢已撤銷的舊單，正常回傳 `None`。 |
| 6. 只減倉平倉與清理 | 15:03:11.333 交易所成交時間；15:03:15.000 清理驗證 | `reduceOnly=true` 市價賣出 **0.016 ETH**，成交價 **1,414.08**，名目 **22.62528 USDT**，費用 **0.00905011 USDT**，有效交易所訂單 ID。交易所保留了第二張 Algo 止損，明確撤單後查得 **0 持倉、0 Algo 掛單、0 一般掛單**。 |
| 7. 私有資金費率歷史 | 15:03:16.532 | CCXT `fetch_funding_history` 成功走完簽名 `GET /fapi/v1/income`，查詢 ETHUSDT 過去 24 小時的 `FUNDING_FEE`，回傳空清單。 |

表內成交時間採交易所成交時間戳，其餘時間採本機記錄的 UTC。完整測試的雙向手續費為 **0.01810105 USDT**，餘額減少 **0.02018105 USDT**。最終 Demo 餘額 **4,999.88370292 USDT**。新 Stage 2 帳本 `data/demo/binance_demo_live.db` 的起始資本為 **4,999.88 USDT**，四捨五入差額 **0.00370292 USDT**。

## 初次測試發現的持倉相容性問題

第一次測試的 **0.016 ETH** 買單於 **15:00:22.832 UTC** 以 **1,424.00** 成交，費用 **0.00911360 USDT**。成交後原 adapter 錯誤拒絕合規持倉。測試立即以 `reduceOnly` 平倉，於 **15:00:23.667 UTC** 以 **1,419.13** 成交，費用 **0.00908243 USDT**。**15:00:28.676 UTC** 查得 0 持倉、0 Algo 掛單、0 一般掛單。此趟使 Demo 餘額減少 **0.09611603 USDT**。

第二趟實際回應確認 Binance `positionRisk` V3 省略 `marginType` 和 `leverage`。adapter 改為用 V3 讀取持倉、方向與價格，並以簽名 `symbolConfig` 查核逐倉與槓桿。市價進場、既有持倉重啟、以及帳戶讀取共用同一項 Binance 設定檢查。回歸案例覆蓋合法逐倉 1×、全倉及 2×；全倉及 2× 均被拒絕。凍結策略、設定與 OOS 檔案維持原樣。完整 pytest 共 125 項通過。[pytest 紀錄](pytest.txt) · [Binance Position Information V3](https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/Position-Information-V3) · [Binance Symbol Configuration](https://developers.binance.com/docs/derivatives/usds-margined-futures/account/rest-api/Symbol-Config)

本次驗證了 Algo 止損的掛單、雙單替換、查詢與撤單，實際平倉走市價 `reduceOnly`。自然觸發止損的成交與滑價，以及持倉跨過結算點後的資金費金額，仍待 Stage 2 累積實際樣本。兩趟受控測試都在獨立程序進行，當時策略 daemon 已停止，受控成交沒有寫入策略 SQLite 帳本。
