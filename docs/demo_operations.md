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

    .\scripts\run.ps1 demo-once -DemoAdapter binance-demo -Capital 1500 -DemoDb data/demo/binance_demo_1500.db
    .\scripts\run.ps1 demo-once -DemoAdapter bybit-demo -DemoDb data/demo/bybit_demo.db

Binance 採用 Demo Algo STOP_MARKET，Bybit 使用 V5 的條件式市場 Reduce-Only 賣單。兩者皆以成交價序列觸發。狀態更新採用已確認成交量，發出市場增倉後立即確認原生止損。為避免中斷保護，先確認新的 reduce-only 止損，再撤舊單。若新單無法確認且現有保護不足，執行層會嘗試保護性減倉並記錄 halt。意圖已記錄但回覆不明時先停新倉，啟動後對帳，禁止重送相同入場。不同程序不可共用同一個 Demo 帳戶。私有 API 成交與止損須在具備金鑰時先做帳戶整合驗證。

Binance Demo 與本機紙上帳戶預設套用主網公開 `exchangeInfo` 的數量步長、價格刻度與最低名目。Binance Demo 同時保留原生場域限制。執行程序每四小時更新一次規格快取，將心跳採用的版本寫入 SQLite。若要獨立比較規格，可在 Python CLI 指定 `--no-mainnet-spec-overlay` 並另建帳本。合規的 reduce-only 全平與保護性退出豁免最低名目。既有 Demo 殘量若只符合 Demo 數量步長，退出仍按原生步長送出，並留下主網不相容標記。部分成交按實際數量入帳，立即驗證或重掛殘量止損。無法確認保護時，停新倉並嘗試 reduce-only 平倉。 [Binance 公開規格](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Exchange-Information)

有主網規格限制的 Binance Demo 建議用 **1,500 USDT 模擬額度**，也可用 1,000 USDT。兩個額度都比 300 USDT 更容易測到 BTC 和 ETH 同時入場及調倉。以本次 smoke 的 BTC 簿頂賣價 47,452.9 USDT 為例，`0.001 BTC` 約為 47.45 USDT，低於 50 USDT 最低名目。符合步長與門檻的最小開倉為 `0.002 BTC`，約 94.91 USDT，占 300／1,000／1,500 USDT 帳戶的 31.6%／9.5%／6.3%。300 USDT 帳戶的較小 BTC 指令因此可能被跳過，SQLite 會記 `mainnet_would_reject` 和原因。實際成交取決於訊號權重、當時價格及交易所規格。 [Phase 3.1 公開行情 smoke](../artifacts/verification/demo_smoke_report.md)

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

輸出位於 `artifacts/demo/parity_report.md` 與 `artifacts/demo/daily_status.md`。新帳本用 **1,000 根已收盤 4H K 線**暖機，SQLite 的 `account_meta.warmup_start_utc` 保存精確 UTC 錨點，對帳沿用同一值。舊帳本在升級前的決策使用原錨點，升級後沿用記錄的新錨點。Shadow 按歷史心跳保存的場域規格重建委託量及持倉，分別列出連續訊號、死帶後動作、委託規格、實際成交及費用／資金費／滑價與權益差異。訂單和 4H 決策分別記錄 `continuous_target_qty`、`venue_legal_qty`、`actual_filled_qty` 及主網攔單的旗標與原因。4H 的連續量是目標持倉，規格委託與成交量按方向計算。Binance Algo 有原生觸發時間時會保存該時間；使用成交時間或模型 K 線代理時，帳本會標記來源。止損滑價由觸發價與實際成交價計算，報告列出樣本數、中位數、最差值及與模型 10 bps 的差。

對帳的硬門檻以每根 K 線當時記錄的 Demo 持倉、權益、報價及場域規格，重算凍結策略的訊號、死帶與委託量。帳本以自身的成交、費用、資金費及收盤標記價逐根核對權益。10 bps 的獨立回放繼續顯示 `shadow_order_drift_count` 與報酬追蹤誤差，實際滑價造成的步長或死帶差異只列在追蹤結果。缺少新版逐步狀態的舊區間會標記資料不足。

Phase 3 私有 Demo 前向驗收須同時符合以下條件。紙上和歷史 Mock 的止損樣本不計入。

- 已完成的 4H 連續訊號對帳為 **100%**，含兩幣分數及權重，且委託規格及實際成交差異可解釋。
- 持倉心跳的原生止損保護覆蓋率為 **100%**，無漏判觸發、未解除的工程停機或資料缺口。
- 費用、資金費及滑價能逐筆歸因，權益殘差絕對值不高於 **0.01 USDT**，成交和資金費紀錄齊備。
- 至少累積 **5 筆實際私有 Demo 原生止損成交**。樣本不足時 `Live readiness` 顯示 `INSUFFICIENT`，與一般回放的 `Gate` 分開。

缺失或無法驗證的伺服器止損、預期 K 線逾 180 秒未到齊、連續三次 API 錯誤、凍結雜湊不符及無法對帳的成交會停新倉。每 UTC 日最多八個一般下單意圖。**15% 與 20% 回撤只記錄告警**，Supervisor 會列入 `daily_status.md`，並在啟用 `-Notify` 且設定 webhook 時發送 Discord 通知。Demo 預設沒有回撤硬停。需要時可明確指定 `--catastrophe-drawdown-halt 0.25` 或更高門檻。Supervisor 的 SQLite 寫入限於停機旗標及原因。排查時保留原始帳本與報告，停掉單一執行程序並在 Demo 核對成交、持倉及有效止損。

## 人工解除停機

`demo-status` 與啟用時的 Discord 通知會列出帳本中的 `halt_reason` 及 `supervisor_reason`。先停止常駐程序，核對持倉與止損，並記下解除原因。若因休眠漏心跳，先執行一次 `demo-once` 完成補帳，再評估是否解除。

```powershell
& .\.venv\Scripts\python.exe -m crypto_quant.demo_bot --db data/demo/demo_trading.db --clear-halt --reason "verified flat after laptop wake"
```

這個離線指令會取得帳本的獨占執行鎖，核對凍結雜湊，拒絕尚有 `pending_buy` 的帳本，並在同一筆交易內先追加不可更新或刪除的 `operator_resume` 稽核，再清除停機旗標、原因與 API 錯誤計數。解除後先執行 `demo-once`，確認交易所止損，再重啟常駐程序。解除前生成的對帳報告須重跑，新的工程異常仍會停新倉。
