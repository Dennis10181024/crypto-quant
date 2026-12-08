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

輸出位於 artifacts/demo/parity_report.md 與 artifacts/demo/daily_status.md。每次對帳使用指定資料庫的起始時間、固定暖機錨點、已完成 15m 時段與獨立凍結引擎。比對 4H 權重、交易方向、數量和止損事件，並計算費用、資金成本、10 bps 與實測滑價的報酬與差額。尚無完整交易及止損樣本時顯示 INSUFFICIENT。只有當日誌記載的精度或最低名目限制與該筆 Shadow 需求及實際數量同時相符，報告才將該筆委託差異列為有明確原因。後續持倉變動仍逐筆比較。私有 Demo 的止損以成交時間確定屬於收盤前或下一根開盤後，場域行情及帳戶費率的實際影響仍需用 Demo 交易驗證。

HALT_NEW_ENTRIES 會在標記回撤達 15%、預期 K 線逾 180 秒仍未到齊、連續三次 API 錯誤或其他無法對帳時鎖定。每 UTC 日最多八個一般下單意圖。開倉與部分調整須符合最低名目金額，符合數量步長的 reduce-only 全平和保護性退出豁免。Supervisor 不讀取金鑰也不接觸交易所，它的 SQLite 寫入限定 supervisor_halt 和原因。排查時保留原始帳本與報告，停掉單一執行程序後確認已完成成交、是否還有持倉及有效止損，再由操作者決定是否續跑。遇到不明倉位時，先在 Demo UI 核對持倉及保護單。
