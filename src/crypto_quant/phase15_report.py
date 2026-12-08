"""Render the standalone Phase 1.5 development report."""
from math import isinf

from tabulate import tabulate

from .strategies.snr_1h_confirm import T3

PERCENT = {"net_return", "gross_return", "cagr", "mdd", "win_rate", "long_exposure", "short_exposure", "annualized_turnover"}
TITLES = {
    "net_return": "Net return", "gross_return": "Gross return", "cagr": "CAGR", "mdd": "MDD",
    "recovery_days": "Recovery days", "underwater_days": "Days underwater", "sharpe_365": "Sharpe 365d",
    "sortino": "Sortino", "calmar": "Calmar", "closed_trades": "Closed", "win_rate": "Net win rate",
    "payoff_ratio": "Payoff", "expectancy_r": "Exp. R", "expectancy_usdt": "Exp. USDT", "profit_factor": "PF",
    "long_exposure": "Avg long", "short_exposure": "Avg short", "annualized_turnover": "Annual turnover",
    "mean_holding_hours": "Mean hold h", "gross_pnl_usdt": "Price PnL", "taker_fees": "Taker / spot fees",
    "slippage_cost": "Slippage", "funding_pnl": "Net funding", "insurance_credit": "Insurance", "net_pnl_usdt": "Net PnL",
    "max_gross": "Max marked gross", "min_order_usdt": "Min order USDT", "min_order_skips": "Small orders skipped",
    "liquidations": "Liquidations", "cap_interventions": "Cap exits", "long_closed_pnl": "Closed long PnL",
    "short_closed_pnl": "Closed short PnL", "short_funding": "Closed short funding", "short_closed": "Closed shorts",
}


def fmt(value, key=""):
    if value is None:
        return "—"
    if isinf(value):
        return "∞" if value > 0 else "−∞"
    if key in PERCENT:
        return f"{value:.4%}"
    if key == "max_gross":
        return f"{value:.7f}×"
    return f"{value:,}" if isinstance(value, int) else f"{value:.5f}"


def tab(rows, keys, index="Run"):
    return tabulate([[name, *[fmt(row.get(key), key) for key in keys]] for name, row in rows],
                    headers=[index, *[TITLES.get(key, key.replace("_", " ")) for key in keys]],
                    tablefmt="github", disable_numparse=True)


def render(result):
    main, yearly = result["main"], result["yearly"]
    choice, winning, passed = result["choice"], result["winner_trend"], result["passing"]
    random, checks = result["random"], result["checks"]
    failed = [key for key, value in checks[choice].items() if value is False and key != "bear_defense"]
    main_rows = list(main.items())
    random_rows = [(f"Random {q}", {key: stats[q] for key, stats in random.items()}) for q in ("p50", "p90", "p95")]
    decision = "GO" if passed else "NO-GO"
    next_phase = (f"Advance **{choice}** for a frozen one-shot 2025–2026 OOS preregistration. "
                  "Use its fixed trading rules as the primary test before adding any ML overlay."
                  if passed else f"Keep the OOS period sealed. **{choice}** leads on development Sharpe and remains "
                  f"the first candidate for further development checks. It missed {', '.join(failed)}.")
    lines = [
        "# Phase 1.5 trend and confirmed-SNR development report", "", "## Decision", "",
        f"**{decision}.** {next_phase}", "",
        f"{choice} returned **{fmt(main[choice]['net_return'], 'net_return')}** net, with Sharpe "
        f"**{fmt(main[choice]['sharpe_365'])}**, MDD **{fmt(main[choice]['mdd'], 'mdd')}** and "
        f"PF **{fmt(main[choice]['profit_factor'])}** across {main[choice]['closed_trades']} closed positions. "
        f"{winning} was the Sharpe-ranked trend reference for the 100-seed control, whose p90 net return "
        f"was {fmt(random['net_return']['p90'], 'net_return')}.", "",
        f"Repaired hourly SNR closed {main[T3]['closed_trades']} positions and returned "
        f"{fmt(main[T3]['net_return'], 'net_return')}. Net expectancy was {fmt(main[T3]['expectancy_usdt'])} USDT "
        f"per position with PF {fmt(main[T3]['profit_factor'])}.", "",
        "## Material Passport", "",
        "- Executed on the verified Binance USDⓈ-M BTCUSDT and ETHUSDT inputs for UTC 2020-01-01 through "
        "2024-12-31. The 2025+ window remained sealed. The sole market inputs were the Phase 1 processed 15m, 1H, "
        "4H and funding Parquet files.",
        f"- Processed input manifest SHA-256 **{result['input_hash']}**.",
        f"- Phase 1 configuration SHA-256 **{result['config_hash']}**.",
        "- Reproduce with **python -m crypto_quant.phase15** in the repository virtual environment. "
        "Phase 1 performance is replayed from the same inputs for cumulative DSR.",
        "", "## Main performance", "",
        tab(main_rows + random_rows, ("net_return", "gross_return", "cagr", "mdd", "recovery_days", "underwater_days",
                                     "sharpe_365", "sortino", "calmar")), "",
        tab(main_rows + random_rows, ("closed_trades", "win_rate", "payoff_ratio", "expectancy_r", "expectancy_usdt",
                                     "profit_factor", "long_exposure", "short_exposure", "annualized_turnover")), "",
        "Gross equity keeps actual quantities and adds back funding and execution effects. MDD is marked every "
        "15 minutes. Recovery measures days from the deepest trough back to its preceding peak. Days underwater "
        "run from that peak to recovery or to the end of development if unrecovered. Sharpe and Sortino use UTC "
        "daily returns and 365-day annualization. Exposure averages include cash periods. Two-way annual turnover "
        "is executed notional divided by average 15m equity and elapsed years. Net wins are strictly positive after "
        "costs. Payoff divides the average net USDT win by the absolute average net USDT loss. Resizes and "
        "partial exits stay in their originating episode. R uses stop risk committed on entries "
        "and subsequent additions. Passive and random controls have no strategy stop-risk denominator.", "",
        "## Cost and funding attribution", "",
    ]
    costs = [(f"{name} · {side}", row) for name, group in result["costs"].items() for side, row in group.items()]
    lines += [tab(costs, ("gross_pnl_usdt", "taker_fees", "slippage_cost", "funding_pnl", "insurance_credit", "net_pnl_usdt")),
              "", "Fees and slippage are positive costs. Funding and price PnL are signed. Perpetual benchmarks "
              "replay Phase 1 assumptions, including 5 bps slippage and a 1% initial funding reserve. B1 is "
              "equal-weight at entry and drifts thereafter. Spot benchmarks are proxies using the traded perpetual "
              "price path, zero funding and a 10 bps entry fee, with a fee-free terminal valuation. A separate "
              "spot execution or basis series was unavailable within the specified inputs.", "",
              "### Funding guard counterfactual", ""]
    funding_rows = []
    for name, counterfactual in result["unthrottled"].items():
        actual, unguarded = result["costs"][name]["all"], counterfactual["attribution"]["all"]
        funding_rows.append([name, fmt(actual["funding_pnl"]), fmt(unguarded["funding_pnl"]),
                             fmt(actual["funding_pnl"] - unguarded["funding_pnl"]), fmt(actual["net_pnl_usdt"]),
                             fmt(unguarded["net_pnl_usdt"]), fmt(actual["net_pnl_usdt"] - unguarded["net_pnl_usdt"])])
    lines += [tabulate(funding_rows, headers=["Trend", "Guard funding", "No guard funding", "Funding saved",
                                            "Guard net PnL", "No guard net PnL", "Change in net PnL"],
                      tablefmt="github", disable_numparse=True), "",
              f"Raw BTC perpetual net funding was **{fmt(result['costs']['B0_BTC_Perp']['all']['funding_pnl'])} USDT**. "
              "The guard-on/off comparison measures the change within each fixed rule. Buy-and-hold funding also "
              "reflects different time in market, direction and position size.", "", "## Calendar-year results", "",
              "Returns and drawdowns use marked equity. Episode statistics and side PnL use closing year. "
              "Positions spanning year-end can contribute marked return in both years.", ""]
    for year in range(2020, 2025):
        lines += [f"### {year}" + (" bear market" if year == 2022 else ""), "",
                  tab([(name, data[year]) for name, data in yearly.items()],
                      ("net_return", "gross_return", "mdd", "sharpe_365", "closed_trades", "expectancy_usdt",
                       "long_closed_pnl", "short_closed", "short_closed_pnl", "short_funding")), ""]
        if year == 2022:
            bear, b0 = yearly[choice][year], yearly["B0_BTC_Perp"][year]
            lines += [f"{choice} returned {fmt(bear['net_return'], 'net_return')} with {fmt(bear['mdd'], 'mdd')} MDD "
                      f"against {fmt(b0['net_return'], 'net_return')} and {fmt(b0['mdd'], 'mdd')} for BTC perpetual. "
                      f"Its {bear['short_closed']} closed shorts contributed {fmt(bear['short_closed_pnl'])} USDT net.", ""]
    lines += ["## Random timing and direction", "",
              f"**{winning}** is the trend reference by baseline Sharpe, using net return as the tie-breaker. "
              "Each of 100 schedules preserves observed episode lengths, mean signed weights and long/short counts "
              "within symbol. Episodes are permuted and idle calendar intervals are randomized. Long-only references "
              "produce long-only schedules. The schedules are fixed before prices at randomized dates are replayed. "
              "Episodes use assigned time exits and share the execution, margin and funding ledger. "
              "The null is conditional on observed episode characteristics. Exposure drift and execution constraints "
              "can change the realized holding and exposure match.", "",
              tab([(winning, main[winning]), *random_rows],
                  ("net_return", "sharpe_365", "long_exposure", "short_exposure", "mean_holding_hours", "closed_trades")), "",
              f"Plus-one upper-tail Monte Carlo fraction **{result['upper_tail']:.5f}**. Percentiles use nearest ranks. "
              f"Recovery time percentiles use {random['recovery_days']['valid']} seeds whose deepest drawdown recovered. "
              "All five variants are compared with the same p90 return, with exposure matching to the selected trend run.",
              "", "## Slippage stress and 300 USDT pilot", ""]
    rows = [(f"{name} · {key} bps" if isinstance(key, int) else f"{name} · 300 USDT at 10 bps", row)
            for name, cases in result["stress"].items() for key, row in cases.items()]
    lines += [tab(rows, ("net_return", "sharpe_365", "mdd", "profit_factor", "expectancy_usdt", "closed_trades",
                        "min_order_usdt", "min_order_skips", "max_gross", "cap_interventions", "liquidations")), "",
              "Minimum executed notional covers entries, resizes and discretionary TP1 orders. Protective and "
              "flattening reduce-only exits can close residual dust. The pilot uses continuous quantities and the "
              "prescribed 10 USDT floor.", "", "## Bootstrap and deflated Sharpe", "",
              "The 95% percentile intervals use 2,000 circular draws of 14-day UTC return blocks with matching "
              "exit-day episode totals. DSR uses daily Sharpe dispersion around the zero-skill null and adjusts "
              "for skew, kurtosis and the listed nominal trial counts. Benchmarks, randomized schedules, funding "
              "counterfactuals and stress tests are diagnostics outside the selection count.", ""]
    intervals = [[name, TITLES[key], fmt(item["lower_95"], key), fmt(item["upper_95"], key), item["valid"]]
                 for name, stats in result["bootstrap"].items() for key, item in stats.items()]
    lines += [tabulate(intervals, headers=["Run", "Metric", "Lower 95%", "Upper 95%", "Valid"],
                      tablefmt="github", disable_numparse=True), ""]
    d1, d15, d9 = result["dsrs"]
    lines += [f"Daily Sharpe hurdles are **{d1['hurdle_sharpe_daily']:.7f}** for Phase 1 (N=4), "
              f"**{d15['hurdle_sharpe_daily']:.7f}** for Phase 1.5 (N=5) and "
              f"**{d9['hurdle_sharpe_daily']:.7f}** cumulatively (N=9).", "",
              tabulate([[name, fmt(d1["probability"].get(name)), fmt(d15["probability"].get(name)), fmt(prob)]
                        for name, prob in d9["probability"].items()],
                       headers=["Run", "Phase 1 DSR", "Phase 1.5 DSR", "Cumulative DSR"],
                       tablefmt="github", disable_numparse=True), "", "## Development gates", ""]
    gate_columns = [k for k in next(iter(checks.values())) if k not in {"years_positive", "bear_defense"}]
    lines += [tabulate([[name, *[("Pass" if check[k] else "Fail") for k in gate_columns], check["years_positive"],
                        "Yes" if check["bear_defense"] else "No"] for name, check in checks.items()],
                      headers=["Run", *gate_columns, "Positive years", "2022 defense"],
                      tablefmt="github", disable_numparse=True), "",
              "The 20 bps gate requires positive post-cost return and expectancy. The bear-defense alternative "
              "requires nonnegative 2022 net return and 2022 MDD at or below 25%. Positive years use net USDT "
              "expectancy across episodes closed in that year. Parameters were fixed before the comparison.", "",
              "## Causal and execution conventions", "",
              "- Both 1D inputs contain 1,827 complete UTC days. A day requires all 96 trade candles. Phase 1's "
              "missing 15m mark bars block execution. Orders can act from the 15m open after the last closed "
              "signal bar. EMA warm-up and rolling statistics use development candles only.",
              "- T1 excludes the current day from Donchian channels. Its funding guard blocks new positions "
              "at +60% / −40% and halves existing weights beyond +80% / −60%. T2 halves both new and existing "
              "weights at its +60% / −40% thresholds. A stopped T2 direction stays blocked until a later "
              "closed score falls under the same-direction 0.25 boundary.",
              "- Trend stops initialize at the fill reference plus or minus the configured ATR distance, then "
              "ratchet using post-entry closed candles. T1 uses its deadband for existing positions. T2 applies "
              "it to entries and same-side resizes. Zero targets flatten, and reversals reduce before adding.",
              "- Hourly SNR retains Phase 1's 1.2 ATR impulse and 0.05 ATR breakout. A BOS starts a fresh watchlist. "
              "The first wick overlap after the two exempt bars consumes the watched zone. The nearest valid "
              "zone to the rejection close wins. The nearest outer confirmed 1H swing or zone edge anchors "
              "the stop with the inherited 0.5 ATR buffer. Both the rejection and the slippage-adjusted entry "
              "must have 1.2–4.5 ATR of risk. The latest closed 4H close, EMA50 and EMA200 must align with the trade "
              "direction, with the corresponding closed 24-hour funding gate at +60% / −40%.",
              "- Hourly SNR takes half at 1.5R, moves the runner stop by 12 bps and trails it using the last "
              "closed hourly ATR and completed 15m extremes. An overlapping original stop wins before TP1. "
              "A TP1 candle that also reaches the new runner stop exits the runner there. The time stop is 96 hours.",
              "- Funding settles on carry-in quantities at 00:00, 08:00 and 16:00 UTC using mark-open notional. "
              "Isolated margin uses mark prices and a 0.5% maintenance fraction. An opening maintenance breach "
              "takes liquidation precedence. Intrabar stops precede favorable exits. Admission reserves 1× collateral, "
              "execution friction and headroom through protective stops. Marked leverage is checked after opening "
              "and closing actions. Gaps can require immediate deleveraging. Bar data does not resolve tick-level leverage.",
              "", "### Hourly SNR funnel", ""]
    funnel = ("strong_bos", "bos_with_zone", "zone_retests", "structure_outside_atr_bounds", "confirmed_entries")
    lines += [tab(list(result["snr_funnel"].items()), funnel, index="Symbol"), "",
              "The companion pytest transcript records the full Phase 1 and 1.5 test run."]
    return "\n".join(lines)
