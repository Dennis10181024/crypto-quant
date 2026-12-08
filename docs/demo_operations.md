# Phase 3 Demo 操作手冊

Phase 3 使用凍結的 T2_Trend4H_LO。每次啟動與每輪心跳皆檢查 preregistration 內的程式及設定雜湊。預設為無金鑰本機紙上帳戶，僅對 Binance USDⓈ-M 公開行情發 GET 請求。Demo 私有客戶端只允許指定 Demo 主機。此版本封閉所有正式帳戶下單路徑，CLI 會檢查正式環境雙重開關後拒絕使用正式私有端點。

## Windows 快速啟動

在專案根目錄使用 PowerShell。

    .\scripts\run.ps1 demo-init
    .\scripts\run.ps1 demo-once
    .\scripts\run.ps1 demo-run

| 動作 | 用途 |
|---|---|
| demo-init | 初始化 SQLite 結構與凍結雜湊檢查 |
| demo-once | 執行最新一個 15m 心跳與可用的 4H 決策 |
| demo-run | 保持本機前景程序，UTC 收盤後約 5 秒開始處理 |
| demo-parity | 重新取得歷史公開資料並輸出獨立 shadow parity |
| demo-status | 輸出日常 Markdown 報告與執行 watchdog |

預設資料庫為 data/demo/demo_trading.db，預設本金 300 USDT。使用 -DemoDb 指定各個測試、不同場域或不同本金的獨立資料庫。既有資料庫會拒絕變更原始場域、初始本金或凍結雜湊。執行程序使用檔案鎖，可避免同一 SQLite 同時有兩個下單寫入者。

本機模式以真實簿頂 bid/ask 模擬一般市場成交，使用 5.5 bps 手續費和歷史 8h 資金費率。保護性止損存入本機持久狀態，使用公開閉合 15m K 線模擬觸發，並採 10 bps 模擬止損滑價。此模式的訂單存在本機。它的 15m 觸價時間粒度與永續交易所原生止損不同。公開市場的真實 stepSize、tickSize 及高於 10 USDT 的最小委託額會限制模擬下單。

## 交易所 Demo

安裝 requirements.txt 的 CCXT 版本。PowerShell 的 Demo 動作會在缺少 CCXT 時安裝該依賴。

從 .env.example 建立本機 .env，填入對應的 Binance USDⓈ-M Demo 或 Bybit V5 Demo 專用 API key 與 secret。請用獨立、單向、USDT Demo 帳戶。第一次執行須無持倉，設定的 -Capital 應與該帳戶 USDT 權益相符。接續原帳戶請使用同一資料庫。Bybit 需支援獨立保證金的 UTA。隔離保證金、1× 槓桿、持倉方向和專用交易對會核對。

    .\scripts\run.ps1 demo-once -DemoAdapter binance-demo -DemoDb data/demo/binance_demo.db
    .\scripts\run.ps1 demo-once -DemoAdapter bybit-demo -DemoDb data/demo/bybit_demo.db

Binance 採用 Demo Algo STOP_MARKET，Bybit 使用 V5 的條件式市場 Reduce-Only 賣單。兩者皆以成交價序列觸發。狀態更新採用已確認成交量，發出市場增倉後立即確認原生止損。為避免中斷保護，先確認新的 reduce-only 止損，再撤舊單。若新單無法確認且現有保護不足，執行層會嘗試保護性減倉並記錄 halt。意圖已記錄但回覆不明時先停新倉，啟動後對帳，禁止重送相同入場。不同程序不可共用同一個 Demo 帳戶。私有 API 成交與止損須在具備金鑰時先做帳戶整合驗證。

Binance Demo 預設套用主網公開 `exchangeInfo` 的數量步長、價格刻度與最低名目，並保留 Demo 場域本身的限制。執行程序每四小時更新一次規格快取，將心跳採用的版本寫入 SQLite。若僅要測 Demo 自身規格，可用 `python -m crypto_quant.demo_bot --once --adapter binance-demo --no-mainnet-spec-overlay`，建議使用獨立帳本。合規的 reduce-only 全平與保護性退出豁免最低名目。既有 Demo 殘量若只符合 Demo 數量步長，退出仍按原生步長送出，並留下主網不相容標記。部分成交後立即核對或重掛實際剩餘量的止損。 [Binance 公開規格](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Exchange-Information)

- Binance 的 Demo 基於 CCXT Demo URL。Binance Algo 下單與查單使用官方路由。 [Binance Algo API](https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Algo-Order)
- Bybit 使用 Demo host 且須以 Demo 介面配置 API 金鑰。 [Bybit V5 Demo](https://bybit-exchange.github.io/docs/v5/demo) · [Bybit 條件式下單](https://bybit-exchange.github.io/docs/v5/order/create-order)

## 24/7 排程

先完成一次 demo-once。執行 demo-run 或用目前帳號開啟 Windows 工作排程器並建立工作。

- 設定登入時或機器啟動時觸發，並設定失敗後重新啟動。
- 以 powershell.exe 為程式。引數使用 -NoProfile -WindowStyle Hidden -File "C:\Users\Denni\Desktop\crypto-quant\scripts\run.ps1" demo-run。起始資料夾填專案根目錄。如需在互動桌面之外執行，可在一般設定選擇「不論使用者登入與否均執行」。
- 在設定中選擇已有執行個體時不啟動新的個體。停用短期執行時間限制。請保留現有電源和帳號設定，確認主機可連線且時間同步。
- 手動處理時使用 Ctrl+C 或排程器的結束命令。相同資料庫重啟會保留風控與訊號紀錄。停機時交易所 Demo 已掛出的原生止損會留在交易所，本機模擬的委託要等程序復原才會處理。
- 可另建立每日 demo-status 工作或手動執行。使用 -Notify 且提供 DISCORD_WEBHOOK_URL 時才會向 Discord 發送訊息。Webhook 請視為密鑰。

## Shadow 與安全檢核

    .\scripts\run.ps1 demo-parity -DemoDb data/demo/demo_trading.db
    .\scripts\run.ps1 demo-status -DemoDb data/demo/demo_trading.db

輸出位於 artifacts/demo/parity_report.md 與 artifacts/demo/daily_status.md。新帳本用 **1,000 根已收盤 4H K 線**暖機，錨點記入 SQLite，對帳沿用同一錨點。舊帳本在升級前的決策使用原錨點，升級後沿用記錄的新錨點。Shadow 按歷史心跳保存的場域規格重建委託量及持倉，分別列出訊號、委託規格、實際成交、費用、資金成本及滑價的差異。尚無完整交易及止損樣本時顯示 INSUFFICIENT。訂單逐筆記錄連續數量、規格量與實際成交量。4H 決策另列連續目標部位、按方向計算的規格委託量及實際成交量。Binance Algo 有原生觸發時間時會保存該時間；使用成交時間或模型 K 線代理時，帳本會標記來源。止損滑價以觸發價及實際成交價計算，包含跳空。

缺失或無法驗證的伺服器止損、預期 K 線逾 180 秒未到齊、連續三次 API 錯誤、凍結雜湊不符及部分成交等異常會停新倉。每 UTC 日最多八個一般下單意圖。**15% 與 20% 回撤只記錄告警**，Supervisor 會列入報告，並在啟用 `-Notify` 且設定 webhook 時發送 Discord 通知。需要額外回撤硬停時，可明確指定 `--catastrophe-drawdown 0.25` 或更高門檻。Supervisor 的 SQLite 寫入限於停機旗標及原因。排查時保留原始帳本與報告，停掉單一執行程序並在 Demo 核對成交、持倉及有效止損。
