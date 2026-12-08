# Phase 3 交易所規格核對

查核日為 2026-12-08。下列數值來自免金鑰市場資料，未送出訂單。交易所明文規則、兩個環境的即時回傳及據此推算的金額分列如下。

## 300 USDT 是否買得到策略要的部位

直接讀取 Binance USDⓈ-M `exchangeInfo` 的 `MARKET_LOT_SIZE`、`PRICE_FILTER`、`MIN_NOTIONAL`，再用同環境 `premiumIndex` 的標記價估算。對市價開倉，最小數量同時受名目下限與合約數量步進約束。表中「最小增倉」是以該時點標記價計算的規則下限，實際送單時必須重新檢核。[官方規則定義](https://developers.binance.com/zh-CN/docs/products/derivatives-trading-usds-futures/common-definition) · [主網規格](https://fapi.binance.com/fapi/v1/exchangeInfo) · [主網標記價](https://fapi.binance.com/fapi/v1/premiumIndex) · [Demo 規格](https://demo-fapi.binance.com/fapi/v1/exchangeInfo) · [Demo 標記價](https://demo-fapi.binance.com/fapi/v1/premiumIndex)

| 環境與幣種 | 標記時間 UTC | 標記價 USDT | 市價 minQty / stepSize | 價格 tick | 最低名目 USDT | 最小增倉 |
|---|---|---:|---:|---:|---:|---:|
| 主網 BTCUSDT | 09:05:23 | 47,761.10 | 0.001 / 0.001 | 0.10 | 50 | 0.002 BTC ≈ 95.52 USDT |
| Demo BTCUSDT | 09:05:24 | 47,785.1110 | 0.0001 / 0.0001 | 0.10 | 50 | 0.0011 BTC ≈ 52.56 USDT |
| 主網 ETHUSDT | 09:05:23 | 1,446.6124 | 0.001 / 0.001 | 0.01 | 20 | 0.014 ETH ≈ 20.25 USDT |
| Demo ETHUSDT | 09:05:24 | 1,447.4261 | 0.001 / 0.001 | 0.01 | 20 | 0.014 ETH ≈ 20.26 USDT |

舉例而言，若 BTC 目標為本金 20%（60 USDT），當時 Binance Demo 有合法的近似買量，主網在該預算下無法開倉。以無條件進位來湊單會把此筆目標推到本金 31.84%。對帳可同時保存理論權重、向下取整量、依環境判定的可送量以及跳單原因。表中開倉測算不能直接套用到減倉、歸零和平倉保護單，也不能回推 OOS 期間交易規格。[合約規格 API](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data#exchange-information) · [Bybit 合約規格 API](https://bybit-exchange.github.io/docs/v5/market/instrument)

## 行情、成交與風險控制

- **已收盤訊號。** Binance 合約 K 線訊息以 `k.x` 標示收盤，Bybit 以 `confirm` 標示。對帳應取兩幣相同 UTC 區間的最後版本、各原始時間戳與實際接收時間，並記下一根開盤至首個可成交報價的差距。Bybit 的即時訊號若取自 Bybit 行情，要另記與 Binance 行情的差額。[Binance K 線](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/ws-streams/market#klinecandlestick-streams) · [Bybit K 線](https://bybit-exchange.github.io/docs/v5/websocket/public/kline)
- **逐筆止損。** Binance `TRAILING_STOP_MARKET` 依掛單後的市場極值與回撤百分比觸發。本策略在 4H 收盤更新 ATR 價位，應逐次同步至伺服器條件市價單。Binance 用 `workingType=CONTRACT_PRICE`、Bybit 用 `triggerBy=LastPrice` 對應回測的合約成交價。Binance 開啟 `priceProtect` 還會多一個價差條件。記錄舊單、替換單、實成交與未保護數量，才能量測替換期間的保護缺口。回測另用標記價檢核強平。[Binance 條件單](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/trade#new-algo-order-trade) · [Bybit 條件單](https://bybit-exchange.github.io/docs/v5/order/create-order) · [本地風控與撮合](../../src/crypto_quant/trend_engine.py)
- **委託回報與成交品質。** Bybit 收到下單請求先回傳 ACK。PostOnly 遇到會立即成交的價格會取消。市價單設 IOC 價限，簿薄或跳價時可能只成交一部分或完全未成交。將成交量、費用、部分成交及撤單剩餘以成交識別碼逐筆入帳。評估 maker 方案時，對全部原始下單意圖計算成交落差，並納入未成交與追價成本。[Bybit 下單規格](https://bybit-exchange.github.io/docs/v5/order/create-order)
- **資金費率。** Binance 的結算週期可能調整，完成結算也有時間差。帳本應記錄每個商品實際 funding timestamp、已公布 rate 與入帳額。延遲開倉或提早平倉會改變曝險路徑，即使避開一次支出也會多出跳價、價差或錯失負 funding 收入的可能。[Binance Funding FAQ](https://www.binance.com/en/support/faq/detail/360033525031) · [Funding 歷史與週期 API](https://developers.binance.com/en/docs/catalog/core-trading-derivatives-trading-usd-s-m-futures/api/rest-api/market-data#get-funding-rate-history)
- **模擬環境。** Binance 說明 Demo 與主網的圖表、訂單簿與成交可能有差異。Bybit Demo 取 Bybit 主網公開行情，但模擬委託不進入真實訂單簿，私有串流另用 Demo，Demo 委託保留七天。這些環境適合檢查對帳、風控和事件順序；真實排隊位置、滑價及數千 USDT 的容量仍須另外量測。[Binance Demo FAQ](https://www.binance.com/en/support/faq/detail/9be58f73e5e14338809e3b705b9687dd) · [Bybit V5 Demo](https://bybit-exchange.github.io/docs/v5/demo) · [Bybit Demo 撮合說明](https://www.bybit.com/en/help-center/article/Demo-Trading)
- **活期與保證金。** Simple Earn 的 APR 可變動，贖回可能受流動性或每日限額影響，官方列出借方違約與極端事件的損失風險。LDUSDT 作為 USDⓈ-M 期貨保證金要求多資產模式，應另建帳評估保證金制度變更。若只把錢放 Earn，應從可即時使用的逐倉資金扣除，另記贖回與調撥，收益以實際可移出資金乘實收利率計算。[Binance 活期產品與風險](https://www.binance.com/en/support/faq/detail/3bd1a6eba20a445da1e94bf6cfa52e80) · [LDUSDT 保證金模式](https://www.binance.com/en/support/announcement/detail/536a32d64d8e43d2b148ab2b93b30b67)
