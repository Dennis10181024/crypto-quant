"""Standalone Phase 2b Markdown, with complete horizons and censored rows."""
from tabulate import tabulate

from .oos_stress import B0_PERP, B0_SPOT, BNB, FEE_VARIANTS, FULL_VARIANTS, HORIZONS, PROTOCOL_CAPITAL, SPOT
from .phase15_report import fmt, tab
from .strategies.regime_adaptive import R1
from .strategies.trend_strategies import T2_LO

VENUES = {T2_LO: "永續", SPOT: "真實現貨 10 bps", BNB: "真實現貨 7.5 bps"}
ALIASES = {**VENUES, B0_PERP: "BTC 永續持有", B0_SPOT: "BTC 實際現貨持有"}
CASES = {"full": "全 OOS", "october_peak": "10 月最高收盤後", "october_01": "固定 10 月 1 日"}
EQ = ("net_return", "gross_return", "cagr", "mdd", "sharpe_365", "calmar")
TRADES = ("closed_trades", "win_rate", "expectancy_usdt", "profit_factor", "long_exposure", "short_exposure",
          "annualized_turnover")
COSTS = ("gross_pnl_usdt", "taker_fees", "slippage_cost", "funding_pnl", "net_pnl_usdt")


def pct(value):
    return fmt(value, "net_return")


def range_table(rows):
    return tabulate([[name, f"{days} 日", data["windows"], pct(data["positive_fraction"]), pct(data["median"]),
                      pct(data["p05"]), pct(data["worst"])] for name, periods in rows for days, data in periods.items()],
                    headers=["策略", "期限", "完整視窗", "正報酬比例", "中位數", "p05", "最差"],
                    tablefmt="github", disable_numparse=True)


def render(data):
    decision = data["decision"]
    selection = decision["recommended"]
    verdict = (f"**GO。建議以 {VENUES[selection]} 進入 Phase 3 的 24/7 Demo Paper Trading 與實盤對帳。**"
               if selection else "**NO-GO。維持現有研究與模擬階段。**")
    full, audits = data["full"], data["audits"]
    peak = data["october_peak"]
    evidence = data["provenance"]
    random = data["random"]
    null = [(f"Random {p}", {key: details[p] for key, details in random["distribution"].items()})
            for p in ("p50", "p90", "p95")]
    pcts = ", ".join(f"{VENUES[name]} {pct(full[name]['net_return'])}" for name in FEE_VARIANTS)
    losses = audits["october_peak"][10][1000]
    defenses = ", ".join(f"{VENUES[name]} {pct(losses[name]['net_return'])}" for name in FEE_VARIANTS)
    lines = [
        "# Phase 2b 冷啟動與任意進場稽核", "", verdict, "",
        f"全期扣除成本後為 {pcts}。從 10 月最高收盤後以 1,000 USDT 冷啟動為 {defenses}。"
        "交易場域以符合檢核的全期淨報酬排序。高點與逐月結果一併揭露。", "",
        "## 資料範圍與完整性", "",
        f"已驗證範圍從 **{data['window']['start_utc']}** 至 **{data['window']['latest_complete_day_utc']}** UTC 當日結束。"
        "此範圍已涵蓋最新完整 UTC 日，沿用原始 Binance 永續、標記價格、資金費率與真實現貨檔案。", "",
        f"已核對 {evidence['source_records']} 筆原始 manifest 紀錄、"
        f"{evidence['raw_payloads_verified']} 個實際快取檔與 {evidence['official_sidecars_verified']} 個官方雜湊。"
        "處理後資料、原始稽核、凍結策略和前次 one-shot 產物也通過 SHA-256 驗證。", "",
        tabulate([[coin, item["futures_15m"], item["spot_15m"], item["funding_8h"],
                   item["mark_untradable_bars"], item["spot_untradable_bars"]]
                  for coin, item in evidence["coverage"].items()],
                 headers=["交易對", "永續 15m", "現貨 15m", "8h 資金費率", "永續不可成交", "現貨不可成交"],
                 tablefmt="github", disable_numparse=True), "",
        "本報告是同一資料窗的獨立壓力稽核。全期回放用於取得逐日市值序列，主績效逐項與已驗證的 Phase 2 結果對帳。"
        "100 組隨機對照沿用原 one-shot 內的完整 seed 紀錄與曝險條件，並重新驗算分位數與尾端比例。"
        "原 one-shot 收據、報告及資料稽核保留原始雜湊。", "",
        "## 全 OOS 報酬與成本", "",
        tab([*full.items(), *null], EQ), "",
        tab([*full.items(), *null], TRADES), "",
        tab([(name, row["costs"]["all"]) for name, row in full.items()], COSTS), "",
        f"永續對照隨機 p50 為 **{pct(random['distribution']['net_return']['p50'])}**，"
        f"p90 為 **{pct(random['distribution']['net_return']['p90'])}**，"
        f"p95 為 **{pct(random['distribution']['net_return']['p95'])}**。"
        f"精確上尾比例為 **{random['upper_tail_numerator']}/{random['denominator']}**。", "",
        "策略永續每次成交付 5.5 bps 手續費與 10 bps 滑價，並按歷史 8h 資金費率結算。"
        "兩個現貨版本使用同一個窗、初始本金與滑價假設下的永續目標指令，在真實現貨市場獨立模擬成交，"
        "分別付 10 或 7.5 bps 手續費，沒有資金費率。實際觸發止損、成交數量與持倉路徑可以不同。"
        "被動 B0 保留 Phase 2 慣例。永續持有比較使用 5 bps 滑價，實際現貨持有使用 10 bps 進場費與期末估值。", "",
    ]
    perp_cost = full[T2_LO]["costs"]["all"]
    for name in (SPOT, BNB):
        cash_cost = full[name]["costs"]["all"]
        extra_fees = cash_cost["taker_fees"] - perp_cost["taker_fees"]
        lift = cash_cost["net_pnl_usdt"] - perp_cost["net_pnl_usdt"]
        lines.append(f"- {VENUES[name]}免除的永續淨資金成本為 {-perp_cost['funding_pnl']:.4f} USDT，"
                     f"手續費差額 {extra_fees:+.4f} USDT，總淨損益差額 {lift:+.4f} USDT。")
    lines += ["", "## 2025 年 10 月高點與固定起點", "",
              f"Binance BTCUSDT 永續 15m 的 10 月最高收盤價為 **{peak['price']:,.2f} USDT**，"
              f"該根收盤時間為 **{peak['close_utc']}**，共同回測起點為下一根開盤 **{peak['first_trade_open_utc']}**。"
              f"同價最高收盤有 {peak['ties']} 根，並列取最早。此高點是事後壓力場景，固定 10 月 1 日起點一併列出。", "",
              "每個場景與本金從 100% 現金、零持倉及清空的交易狀態開始，先前資料只暖機指標。"
              "只有一個不可成交的前置時鐘點能銜接當時已關閉的 4H 訊號。所有有效下單仍從下一根 15m 開盤開始。"
              "R1 是保持凍結規則的診斷對照。空單歸因包含空單實際費用、滑價及資金費率。", ""]
    for name in ("october_peak", "october_01"):
        cases = audits[name][10]
        rows = [(f"{label} · {capital} USDT", row) for capital, runs in cases.items() for label, row in runs.items()]
        lines += [f"### {CASES[name]}", "", f"起點 **{data['starts'][name]}**。", "",
                  tab(rows, ("net_return", "mdd", "sharpe_365", "closed_trades", "expectancy_usdt",
                             "ending_equity_usdt", "lowest_marked_equity_usdt")), "",
                  "R1 分向歸因", "",
                  tab([(f"{capital} USDT · {side} · {runs[R1][side + '_closed']} 筆",
                        runs[R1]["costs"][side]) for capital, runs in cases.items() for side in ("long", "short")], COSTS), ""]
        short_pnl = cases[1000][R1]["costs"]["short"]["net_pnl_usdt"]
        if cases[1000][R1]["short_closed"]:
            lines += [f"R1 空單在該場景的已實現淨損益為 **{short_pnl:+.2f} USDT**。此為實際空單貢獻。", ""]
        else:
            lines += ["R1 在該場景沒有空單成交。", ""]
    lines += ["## 任意日期分析", "",
              "每日滾動視窗使用全 OOS 持續運作的帳戶，每個起點採前一日收盤帳戶價值與第 90 或 180 日收盤比較。"
              "獨立月首測試則每次以 300 USDT 重置，完整期限的最後一根按各場域規則結算。"
              "可能同時缺少 90 日或 180 日的月首會另列至截止日報酬，並排除於完整期限統計。", "",
              "### 每日滾動 90 日與 180 日", "",
              range_table(data["rolling"].items()), "", "### 月首獨立冷啟動摘要", "",
              range_table(data["monthly"]["complete_windows"].items()), ""]
    records = data["monthly"]["rows"]
    for horizon in HORIZONS:
        rows = [[item["start_utc"], *(pct(item["complete"][horizon][name])
                                     if item["complete"][horizon] is not None else "期限未滿" for name in FULL_VARIANTS)]
                for item in records]
        lines += [f"#### {horizon} 日逐月報酬", "",
                  tabulate(rows, headers=["UTC 月首", *(ALIASES[name] for name in FULL_VARIANTS)],
                           tablefmt="github", disable_numparse=True), ""]
    trailing = [[item["start_utc"], item["days_available"],
                 *(pct(item["censored_to_end"][name]) for name in FULL_VARIANTS)]
                for item in records if item["censored_to_end"] is not None]
    lines += ["#### 期限未滿樣本的實際截止日報酬", "",
              tabulate(trailing, headers=["UTC 月首", "觀測日數", *(ALIASES[name] for name in FULL_VARIANTS)],
                       tablefmt="github", disable_numparse=True), "", "## Demo 前檢核與 20 bps 壓力", "",
              "20 bps 生存門檻要求全 OOS 淨報酬與每筆淨期望皆為正。另對三個起點檢查 20 bps 下"
              "的模型風險限制與正的最低市值。300 USDT 帳戶的任意調整最低名目需達 10 USDT，"
              "最高標記曝險不得超過 1.0×，且零清算。保護性 reduce-only 退出可處理尾數。"
              "冷啟動報酬逐項保留，供 Demo 設計風險監控。", ""]
    rows = []
    for case, assumptions in audits.items():
        for cost, capitals in assumptions.items():
            for capital, holdings in capitals.items():
                for name in FEE_VARIANTS:
                    if capital == PROTOCOL_CAPITAL and cost == 10:
                        continue
                    rows.append((f"{CASES[case]} · {capital} · {cost} bps · {VENUES[name]}", holdings[name]))
    lines += [tab(rows, ("net_return", "expectancy_usdt", "min_order_usdt", "min_order_skips", "max_gross",
                         "liquidations", "lowest_marked_equity_usdt")), ""]
    names = (
        ("original_frozen_strategy_go", "原凍結策略 OOS 結論"),
        ("full_default_positive_net_and_expectancy", "全期 10 bps 淨報酬與淨期望皆正"),
        ("full_20bps_positive_net_and_expectancy", "全期 20 bps 淨報酬與淨期望皆正"),
        ("pilot_10bps_all_starts", "300 USDT 三起點 10 bps 通過"),
        ("pilot_20bps_all_starts", "300 USDT 三起點 20 bps 通過"),
        ("standard_capital_safe_under_20bps", "1,000 USDT 三起點 20 bps 風控通過"),
    )
    lines += [tabulate([[VENUES[name], *("PASS" if outcomes["checks"][key] else "FAIL" for key, _ in names)]
                        for name, outcomes in decision["variants"].items()],
                       headers=["場域", *(label for _, label in names)],
                       tablefmt="github", disable_numparse=True), "",
              "Demo 對帳應保留 4H 收盤訊號時間、下一 15m 開盤的指令、實際成交和費用、"
              "資金費率結算、止損與交易所最小單位，以便與本回放逐筆核對。", "",
              "## 可重現性", "",
              f"- 凍結策略 commit **{evidence['phase15_commit']}**。",
              f"- 處理後輸入 manifest SHA-256 **{evidence['processed_manifest_sha256']}**。",
              f"- 原始輸入 manifest SHA-256 **{evidence['raw_manifest_sha256']}**。",
              "- 使用專案虛擬環境執行 **python -m crypto_quant.oos_stress --allow-sealed-oos**。",
              "- 原始資料稽核與先前一次性結果可交叉核對。 [資料稽核](oos_data_quality.md) · [Phase 2 原始報告](final_oos_report.md)"]
    return "\n".join(lines)
