"""Standalone Phase 1.6 development research report."""
from tabulate import tabulate

from .phase15_report import TITLES, fmt
from .strategies.regime_adaptive import R1, R2, R3, VARIANTS
from .strategies.trend_strategies import T2_LO

STATES = ("BULL", "BEAR", "SIDEWAYS")
EQ = ("net_return", "gross_return", "cagr", "mdd", "recovery_days", "underwater_days",
      "sharpe_365", "sortino", "calmar")
TRADE = ("closed_trades", "win_rate", "payoff_ratio", "expectancy_r", "expectancy_usdt",
         "profit_factor", "long_exposure", "short_exposure", "annualized_turnover")
COST = ("gross_pnl_usdt", "taker_fees", "slippage_cost", "funding_pnl", "net_pnl_usdt")
RETURNS = ("windows", "positive_fraction", "median", "p05", "worst")
ALIASES = {R1: "R1", R2: "R2", R3: "R3", T2_LO: "T2 LO", "B0_BTC_Perp": "BTC perp"}
LABELS = {**TITLES, "positive_fraction": "Positive windows", "median": "Median return", "p05": "p05 return",
          "worst": "Worst return", "windows": "Complete windows", "episode_funding": "Episode funding",
          "long_episode_pnl": "Long episode net", "short_episode_pnl": "Short episode net",
          "period_net_pnl": "Marked period net", "period_funding": "Settled period funding",
          "max_gross": "Max marked gross", "min_order_usdt": "Min order USDT"}
PERCENT_ONLY = ("fraction", "positive_fraction", "median", "p05", "worst")


def value(item, key):
    return f"{item:.4%}" if item is not None and key in PERCENT_ONLY else fmt(item, key)


def table(rows, keys, title="Run"):
    return tabulate([[name, *(value(row.get(key), key) for key in keys)] for name, row in rows],
                    headers=[title, *(LABELS.get(key, key.replace("_", " ")) for key in keys)],
                    tablefmt="github", disable_numparse=True)


def _quantile(table, q):
    return {key: metrics.get(q) for key, metrics in table.items()}


def render(data):
    main, candidate = data["main"], data["recommended_candidate"]
    main_rows = list(main.items())
    random = data["random"]
    best = data["best_regime"]
    random_rows = [(f"Random {q}", _quantile(random["distribution"], q)) for q in ("p50", "p90", "p95")]
    costs = [(f"{name} · {side}", row) for name, groups in data["costs"].items() for side, row in groups.items()]
    costs += [(f"Random {q} · {side}", _quantile(row, q))
              for q in ("p50", "p90", "p95") for side, row in random["costs"].items()]
    comparison = (f"**{candidate}** earns the sole development recommendation. It led the routed variants "
                  "and exceeded the frozen T2 long-only comparator on full-window net return." if candidate != T2_LO
                  else f"**{T2_LO}** retains the sole development recommendation. Every routed variant "
                  "finished below its full-window net return after costs.")
    lines = [
        "# Phase 1.6 三狀態適應策略開發報告", "",
        "## 單一候選策略", "", comparison, "",
        f"{candidate} returned **{fmt(main[candidate]['net_return'], 'net_return')}** from 2020–2024, "
        f"with Sharpe **{fmt(main[candidate]['sharpe_365'])}** and MDD "
        f"**{fmt(main[candidate]['mdd'], 'mdd')}**. {best} led R1–R3 on net return. "
        "The fixed selection rule ranks the three variants by full-window net return, with Sharpe as a tie-break, "
        "and requires a strict net-return improvement over T2 long-only before replacing it.", "",
        "This iteration used only sealed-development inputs through 2024-12-31 UTC. The repository already has "
        "an earlier Phase 2 one-shot result for the frozen T2 long-only strategy. This candidate comparison "
        "does not create a new pristine test window. A 2025-10 peak-to-present scenario belongs to a separate "
        "authorized evaluation and is outside this report.", "",
        "## 2020–2024 全期績效", "",
        table(main_rows + random_rows, EQ), "", table(main_rows + random_rows, TRADE), "",
        "Gross keeps actual quantities and adds back execution and funding effects. MDD uses 15m marked equity. "
        "Recovery time measures the deepest trough to the preceding peak. Days underwater starts at that peak. "
        "Sharpe and Sortino use UTC days and 365-day annualization. One episode aggregates its partial orders. "
        "Payoff is average positive net USDT divided by absolute average negative net USDT. R uses committed "
        "protective-stop risk. Two-way turnover is executed notional per average equity-year.", "",
        "The two B0 references reproduce Phase 1.5. The perpetual reference keeps its 5 bps slippage, funding "
        "and collateral-reserve rules. The spot reference is a perpetual-price proxy with 10 bps entry fees "
        "and zero funding. Phase 1.6 had no independent development spot data.", "",
        "### 手續費、滑價與資金費率", "",
        table(costs, COST), "",
        "Fees and slippage are shown as positive costs. Funding is signed. Random percentiles are calculated "
        "separately for each metric.", "",
        "## 市場狀態診斷", "",
        "Classifications use the daily closing label. Duration is the mean length of consecutive runs clipped "
        "inside each displayed period. Transitions entering a calendar year are counted on their closing date. "
        "The early indicator warm-up is labeled SIDEWAYS. Its range gate still needs finite ADX and CHOP.",
        "", "### 各幣種的日數比例、平均持續日數與狀態切換", "",
    ]
    diagnostic = []
    for symbol, periods in data["detector"].items():
        for name, item in periods.items():
            row = [symbol, name, item["days"], item["transitions"]]
            for state in STATES:
                status = item["states"][state]
                row.extend([fmt(status["days"]), value(status["fraction"], "fraction"),
                            fmt(status["mean_days_per_run"]), fmt(status["transitions_into"])])
            diagnostic.append(row)
    lines += [tabulate(diagnostic, headers=["Symbol", "UTC period", "Days", "Transitions",
               *[f"{state} {col}" for state in STATES for col in ("days", "%", "mean d", "entries")]],
                       tablefmt="github", disable_numparse=True), ""]
    for symbol, periods in data["detector"].items():
        bear = periods["2022"]["states"]["BEAR"]["fraction"]
        sideways = periods["2023_Jun_Aug"]["states"]["SIDEWAYS"]["fraction"]
        lines.append(f"- {symbol} recorded {value(bear, 'fraction')} BEAR in 2022 and "
                     f"{value(sideways, 'fraction')} SIDEWAYS during June–August 2023. "
                     f"Majority labels were {'met' if bear > 0.5 else 'missed'} for the 2022 BEAR expectation and "
                     f"{'met' if sideways > 0.5 else 'missed'} for the mid-2023 SIDEWAYS expectation.")
    lines += ["", "## 依市場狀態歸因", "",
              "Episode outcomes are grouped by the traded symbol's effective regime at entry. This preserves "
              "realized profitability, win rates and PF. Marked period PnL and settled funding are allocated "
              "by the effective regime during each 15m event. That attribution captures the behavior of "
              "baseline positions that span regimes. Long/short exposure uses the entire sample as its "
              "denominator, so the regime contributions sum to portfolio average gross exposure.", ""]
    for state in STATES:
        rows = [(name, record[state]) for name, record in data["regimes"].items()]
        rows += [(f"Random {q}", _quantile(random["regimes"][state], q)) for q in ("p50", "p90", "p95")]
        lines += [f"### {state}", "",
                  table(rows, ("closed_trades", "win_rate", "profit_factor", "net_pnl_usdt", "episode_funding",
                               "long_episode_pnl", "short_episode_pnl", "period_net_pnl", "period_funding",
                               "long_exposure", "short_exposure")), ""]
    bear = [(ALIASES[name], data["regimes"][name]["BEAR"]["short_episode_pnl"]) for name in VARIANTS]
    mr = [(ALIASES[name], data["regimes"][name]["SIDEWAYS"]["net_pnl_usdt"]) for name in VARIANTS]
    lines += ["BEAR short episode PnL " + ", ".join(f"{name} {pnl:+.2f} USDT" for name, pnl in bear) + ".",
              "SIDEWAYS episode net PnL " + ", ".join(f"{name} {pnl:+.2f} USDT" for name, pnl in mr) + ".", "",
              "## 獨立冷啟動壓力測試", "",
              "The strategy receives flat cash and fresh cooldowns at its start. Its first eligible order can act "
              "at the opening of day one using only the immediately preceding closed bar. An active target under "
              "its normal entry rule is sufficient. For the earliest sample opening, earlier candles were "
              "unavailable and ordinary indicator warm-up still applied. Each ending is liquidated independently.", ""]
    titles = {"2021_peak_to_2022_bear_end": "2021 峰值到 2022 熊市結束",
              "2023_sideways_grind": "2023 盤整區間"}
    for key, item in data["cold_starts"].items():
        rows = [(f"{name} · {capital:,} USDT", row) for name, balances in item["runs"].items()
                for capital, row in balances.items()]
        lines += [f"### {titles[key]}", "",
                  f"{item['start']} through {item['last_day']} UTC inclusive.", "",
                  table(rows, ("net_return", "gross_return", "mdd", "sharpe_365", "profit_factor",
                               "expectancy_usdt", "closed_trades", "min_order_usdt", "max_gross", "liquidations")), ""]
    lines += ["## 任意進場日期", "",
              "Rolling 90-, 180- and 365-day returns use consecutive UTC daily closes of the existing marked "
              "portfolio. Each window starts from the balance just before its first day and ends at its final "
              "close. Overlapping windows share observations and preserve prior positions. The monthly study "
              "starts a separate 300 USDT account per horizon, starting at each of the 60 month opens. "
              "Censored runs still start fresh and stop on December 31, 2024. Those returns are shown separately "
              "and excluded from the 90- or 180-day fixed-horizon statistics.", "",
              "### 每日滾動持有", "",
              table([(f"{name} · {days}d", row) for name, horizons in data["rolling"].items()
                     for days, row in horizons.items()], RETURNS), "",
              "### 每月獨立冷啟動摘要", "",
              table([(f"{name} · {days}d", row) for name, horizons in data["monthly"]["complete_windows"].items()
                     for days, row in horizons.items()], RETURNS), ""]
    monthly = data["monthly"]["rows"]
    order = list(data["monthly"]["complete_windows"])
    for horizon in (90, 180):
        rows = [[row["start"], *(fmt(row["horizons"][horizon].get(name), "net_return")
                                if row["horizons"][horizon] is not None else "censored" for name in order)]
                for row in monthly]
        lines += [f"<details><summary>60 筆逐月冷啟動 · {horizon} 日報酬</summary>", "",
                  tabulate(rows, headers=["UTC start", *(ALIASES[name] for name in order)],
                           tablefmt="github", disable_numparse=True), "", "</details>", ""]
    truncated = [[row["start"], row["available_days"], *(fmt(row["censored_to_dev_end"][name], "net_return") for name in order)]
                 for row in monthly if row["censored_to_dev_end"] is not None]
    lines += ["### 未滿 90 或 180 日的樣本至開發期終點", "",
              tabulate(truncated, headers=["UTC start", "Observed days", *(ALIASES[name] for name in order)],
                       tablefmt="github", disable_numparse=True), "",
              "## 隨機對照與交易成本壓力測試", "",
              f"The 100-seed control matches {best}, the routed variant with highest net return. It fixes "
              "episode durations, signed weights and symbol counts, then permutes episodes and idle periods. "
              "This is a conditional null with matched holding and exposure targets. Actual exposure can "
              "drift with price and available risk headroom.", "",
              table([(best, main[best]), *random_rows],
                    ("net_return", "closed_trades", "long_exposure", "short_exposure", "mean_holding_hours")), "",
              f"Exact plus-one upper-tail Monte Carlo fraction **{random['exceedances'] + 1}/101 = "
              f"{random['p_upper']:.6f}**. The main table includes p50, p90 and p95.", "",
              table([(f"{name} · {key} bps" if isinstance(key, int) else f"{name} · 300 USDT pilot", row)
                     for name, cases in data["slippage_and_pilot"].items() for key, row in cases.items()],
                    ("net_return", "mdd", "sharpe_365", "profit_factor", "expectancy_usdt", "closed_trades",
                     "min_order_usdt", "min_order_skips", "max_gross", "cap_interventions", "liquidations")), "",
              "Pilot minima apply to discretionary orders. Protective reduce-only exits can close residual "
              "dust. Marked 1.0× leverage is checked at the execution engine's opening and closing snapshots.", "",
              "## 95% 區塊自助信賴區間與累計 DSR", "",
              "Intervals use 2,000 draws of 14-day circular blocks on UTC daily returns and same-block exit data. "
              "Cumulative DSR uses four Phase 1 variants, five Phase 1.5 variants and the three Phase 1.6 variants. "
              "Benchmarks, stress runs and randomized controls are outside the trial count.", ""]
    bootstrap = [[name, LABELS.get(key, key), fmt(row["lower_95"], key), fmt(row["upper_95"], key), row["valid"]]
                 for name, metrics in data["bootstrap"].items() for key, row in metrics.items()]
    lines += [tabulate(bootstrap, headers=["Run", "Metric", "Lower", "Upper", "Valid draws"],
                       tablefmt="github", disable_numparse=True), ""]
    dsr = data["cumulative_dsr"]
    lines += [f"Trials **{dsr['trials']}**, daily Sharpe hurdle **{dsr['hurdle_sharpe_daily']:.7f}**.", "",
              tabulate([[name, fmt(prob)] for name, prob in dsr["probability"].items()],
                       headers=["Run", "Cumulative DSR"], tablefmt="github", disable_numparse=True), "",
              "## 實作約定與可重現性", "",
              "- Labels use a closed daily bar and take effect at the next open. Two consecutive directions qualify "
              "a new trend. If a held trend exits on a close and its opposite already qualifies, the state label "
              "can switch directly. An incompatible live position flattens before a later 4H signal can open.",
              "- Trend uses the frozen T2 score, volatility sizing, funding throttle and directional cooldown. "
              "Bull is long-only with 4 ATR and bear is short-only with 3 ATR. Range uses sample STD20 and Wilder "
              "RSI14. Its funding guard blocks crowded new trades. Range positions start from flat, use fixed "
              "2.5 ATR stops at entry reference, and exit on the specified z-score, 24 closed 4H bars or daily "
              "kill-switch. When closing signals coincide, time expiry takes priority over mean target. Resting "
              "stops still precede opening signal exits on a triggered gap.",
              "- Round trips use the unchanged perpetual accounting engine, exact 8h mark-open funding, "
              "5.5 bps taker fees, adverse slippage, isolated maintenance checks and missing-mark execution blocks.",
              f"- Development input manifest SHA-256 **{data['input_manifest_sha256']}**.",
              f"- Frozen Phase 1.5 commit **{data['phase15_commit']}**. Reproduce with "
              "**python -m crypto_quant.phase16** in the local virtual environment.",
              "", "References. [Dreiss CHOP formula](https://www.tradingview.com/support/solutions/43000501980-choppiness-index-chop/) · "
              "[Wilder ADX smoothing and DX](https://chartschool.stockcharts.com/table-of-contents/technical-indicators-and-overlays/technical-indicators/average-directional-index-adx) · "
              "[Deflated Sharpe Ratio](https://doi.org/10.3905/jpm.2014.40.5.094)"]
    return "\n".join(lines)
