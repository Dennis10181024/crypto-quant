"""Standalone Markdown for the fixed 2020–2024 experiment."""
import math

from tabulate import tabulate

from .engine import E1, E2, E3, EXITS

PERCENT = {"net_return", "gross_return", "cagr", "mdd", "fill_rate", "win_rate", "breakeven_rate", "loss_rate",
           "net_return_matched_exposure"}
EQUITY = ("net_return", "gross_return", "cagr", "mdd", "sharpe_365", "sortino", "calmar")
TRADE = ("total_setups", "fill_rate", "closed_trades", "win_rate", "breakeven_rate", "loss_rate", "avg_win_r",
         "avg_loss_r", "payoff_ratio", "expectancy_r", "expectancy_usdt", "profit_factor", "max_consecutive_losses")
LABELS = {
    "net_return": "Net return", "gross_return": "Gross return", "cagr": "CAGR", "mdd": "MDD", "sharpe_365": "Sharpe 365d",
    "sortino": "Sortino", "calmar": "Calmar", "total_setups": "Setups", "fill_rate": "Fill rate",
    "closed_trades": "Closed", "win_rate": "Net wins", "breakeven_rate": "Breakeven", "loss_rate": "Losses",
    "avg_win_r": "Avg win R", "avg_loss_r": "Avg loss R", "payoff_ratio": "Payoff", "expectancy_r": "Exp. R",
    "expectancy_usdt": "Exp. USDT", "profit_factor": "PF", "max_consecutive_losses": "Max loss streak",
    "gross_pnl_usdt": "Gross price PnL", "maker_fees": "Maker fees", "taker_fees": "Taker fees",
    "slippage_cost": "Slippage", "funding_pnl": "Funding", "insurance_credit": "Insurance credit",
    "net_pnl_usdt": "Net PnL", "exposure_bars_equiv": "Gross exposure (bar equivalents)",
    "min_entry_notional": "Min. entry USDT", "leverage_exits": "Cap exits", "liquidations": "Liquidations",
    "net_return_matched_exposure": "Exposure-standardized return",
}


def display(value, key=""):
    if value is None:
        return "—"
    if isinstance(value, int):
        return f"{value:,}"
    if math.isinf(value):
        return "∞" if value > 0 else "−∞"
    if key in PERCENT:
        return f"{value:.3%}"
    if key == "max_close_leverage":
        return f"{value:.6f}×"
    return f"{value:.4f}"


def table(rows, columns, prefix="Run"):
    return tabulate([[name, *[display(row.get(key), key) for key in columns]] for name, row in rows],
                    headers=[prefix, *[LABELS.get(key, key.replace("_", " ")) for key in columns]],
                    tablefmt="github", disable_numparse=True)


def quantile(metrics, q):
    return {key: value.get(q) for key, value in metrics.items()}


def render(data):
    main = data["main"]
    base = main[E1]
    intra = main["SNR_IntradayOnly"]
    patterns = data["pattern_database"]
    random = data["random_control"]
    dists = random["distributions"]
    verdict = "negative" if base["expectancy_usdt"] < 0 else "positive" if base["expectancy_usdt"] > 0 else "flat"
    lines = [
        "# Phase 1 SNR development report",
        "",
        "Binance USDⓈ-M BTCUSDT and ETHUSDT, UTC 2020-01-01 through 2024-12-31. "
        "The 2025+ datasets remained sealed. Parameters were fixed before evaluating the development sample.",
        "",
        "## Verdict",
        "",
        f"**Adjust the structural rules before training LightGBM or a 1D-TCN.** Baseline E1 closed "
        f"**{base['closed_trades']}** trades with **{verdict}** post-cost expectancy of "
        f"**{base['expectancy_usdt']:+.4f} USDT / {base['expectancy_r']:+.4f} R per trade**. "
        f"The pattern dataset contains **{patterns['setups']}** setups, including **{patterns['standalone_fills']}** "
        f"standalone fills and **{patterns['standalone_net_wins']}** standalone net wins. The sample is too sparse for a "
        "reliable chronologically held-out ML comparison, especially for a sequence model.",
        "",
        f"E1 returned {display(base['net_return'], 'net_return')} net with a {display(base['win_rate'], 'win_rate')} "
        f"net win rate and PF {display(base['profit_factor'])}. Omitting 4H trend alignment while retaining the same "
        f"funding filter produced {intra['closed_trades']} closed trades, "
        f"{display(intra['win_rate'], 'win_rate')} net wins and PF {display(intra['profit_factor'])}. "
        f"E3's fixed 1.5R exit returned {display(main[E3]['net_return'], 'net_return')} for the same entry cohort. "
        "All comparisons are development results.",
        "",
        "## Main performance",
        "",
    ]
    main_rows = [*main.items(), *[(f"Control_Rand {q}", quantile(dists, q)) for q in ("p50", "p90", "p95")]]
    lines += [table(main_rows, EQUITY), "", table(main_rows, TRADE), "",
              "Sharpe and Sortino use 365 UTC daily returns per year. MDD uses 15-minute marked equity. Gross return "
              "adds back actual funding and execution effects using the simulated fills, sizes and timing. "
              "P&L statistics group all exit legs under one trade ID. The denominator for each win, breakeven and loss "
              "rate is every closed trade. R uses initial stop risk before friction. The passive benchmarks have no "
              "initial stop, so R and R-based payoff are undefined. Independent marginal percentiles need not describe "
              "the same randomized run.", "", "## Execution friction and funding", "",
              "Attribution is in USDT. Fees and slippage appear as positive costs. Funding and net PnL are signed.",
              ""]
    costs = ("gross_pnl_usdt", "maker_fees", "taker_fees", "slippage_cost", "funding_pnl", "insurance_credit", "net_pnl_usdt")
    attributed = data["attribution"]
    random_segments = random["breakdown_distributions"]
    rows = [(f"{name} · {side}", row) for name, legs in attributed.items() for side, row in legs.items()]
    rows += [(f"Control_Rand p50 · {side}", quantile(row, "p50"))
             for side, row in random_segments["cost_attribution"].items()]
    lines += [table(rows, costs), "", "## Calendar years", "",
              "Returns and MDD are marked within each calendar year. Closed trade counts and trade metrics use exit "
              "year. Passive returns are marked annually, with trade totals booked on final liquidation of the benchmark.",
              ""]
    results = data["yearly"]
    for year in range(2020, 2025):
        label = str(year)
        title = "2022 bear market" if year == 2022 else label
        rows = [(name, series[label]) for name, series in results.items()]
        rows += [(f"Control_Rand {q}", quantile(random_segments["yearly"][label], q)) for q in ("p50", "p90", "p95")]
        lines += [f"### {title}", "", table(rows, ("net_return", "gross_return", "mdd", "sharpe_365", "closed_trades",
                                                   "win_rate", "expectancy_r", "profit_factor", "net_pnl_usdt")), ""]
    lines += ["## Side, session and weekend diagnostics", "",
              "Cohorts use the UTC signal timestamp. Session diagnostics preserve all scheduled hours and weekends. "
              "Asia 00:00–08:00, London 08:00–13:00, US Open 13:00–21:00 and Late Night 21:00–00:00. "
              "Each interval includes its start and excludes its end.", ""]
    diagnostic_columns = ("total_setups", "fill_rate", "closed_trades", "win_rate", "loss_rate", "expectancy_r",
                          "expectancy_usdt", "profit_factor", "net_pnl_usdt")
    selected = [*EXITS, "SNR_IntradayOnly"]
    empty = {"total_setups": 0, "closed_trades": 0, "net_pnl_usdt": 0}
    for group, label, keys in (
        ("side", "Direction", ("long", "short")),
        ("session", "UTC session", ("Asia", "London", "US Open", "Late Night")),
        ("weekpart", "Weekday and weekend", ("Weekday", "Weekend")),
        ("weekend_day", "Saturday and Sunday", ("Saturday", "Sunday")),
        ("hour_utc", "Hourly signals by UTC hour", tuple(f"{i:02d}" for i in range(24))),
    ):
        rows = [(f"{item} · {name}", data["segments"][name][group].get(item, empty)) for item in keys for name in selected]
        for item in keys:
            control = random_segments["segments"].get(group, {}).get(item, {})
            if control:
                rows.append((f"{item} · Control_Rand p50", quantile(control, "p50")))
        if group == "hour_utc":
            lines += ["<details><summary>Hourly signals by UTC hour</summary>", "", table(rows, diagnostic_columns),
                      "", "</details>", ""]
        else:
            lines += [f"### {label}", "", table(rows, diagnostic_columns), ""]
    lines += ["## Random entries and exposure", "",
              "Seeds 0–99 sample after each reference setup closes. Within the same symbol, year, UTC session and "
              "weekday/weekend class, each seed chooses a later calendar bar and preserves the setup side, relative "
              "limit offset, stop distance and target R. The order then follows the same E1 execution model. "
              "The pool uses only the known calendar. Exposure is summed marked gross notional divided by initial equity "
              "in 15-minute bar equivalents. The raw control has variable actual fill and holding exposure. "
              "The standardized control scales realized log return by E1 exposure divided by that seed's realized "
              "exposure. This is an exposure-normalized comparison of completed simulations.", "",
              table([("E1 observed", {**base, "net_return_matched_exposure": base["net_return"]}),
                     *[(name, row) for name, row in main_rows if name.startswith("Control_Rand")]],
                    ("total_setups", "closed_trades", "exposure_bars_equiv", "net_return", "net_return_matched_exposure")),
              "", f"Upper-tail fraction for E1 exposure-standardized return, with the observed result included, "
              f"is **{random['upper_tail_net_return_matched_exposure']:.4f}**. The null is conditional on observed setup "
              "geometry and calendar strata. The Monte Carlo percentiles use nearest ranks.", "",
              "## Stress tests and pilot capital", "",
              table(list(data["stress"].items()), ("closed_trades", "net_return", "mdd", "expectancy_usdt", "expectancy_r",
                                                        "profit_factor", "min_entry_notional", "max_close_leverage",
                                                        "leverage_exits", "liquidations")),
              "", "Stop and forced exits use the same slippage assumption within each stress case. Taker-Everywhere "
              "charges 5.5 bps on every execution and preserves limit pricing and penetration rules. Each stress "
              "reruns the synchronized sizing of E1, E2 and E3. Entry notional is checked against the fixed 10 USDT "
              "Phase 1 minimum. Partial, reduce-only exits can be smaller. Quantities are continuous in the simulator.",
              "", "## Statistical uncertainty", "",
              "The circular moving-block bootstrap uses 2,000 draws of 14-day blocks of daily returns and associated "
              "exit-day trade totals. Intervals are percentile 95%. Daily Sharpe is deflated across the four "
              "strategy variants with estimable Sharpe, using the observed trial Sharpe variance, a zero-mean null, "
              "skewness and kurtosis. The nominal trial count treats correlated variants as independent trials in the "
              "multiple-testing adjustment. Sparse returns and serial dependence limit DSR interpretation. "
              "[Bailey and López de Prado (2014)](https://doi.org/10.3905/jpm.2014.40.5.094).", ""]
    bootstrap = []
    for name, intervals in data["block_bootstrap_95"].items():
        for key, interval in intervals.items():
            bootstrap.append([name, LABELS[key], display(interval["lower_95"], key),
                              display(interval["upper_95"], key), interval["valid"]])
    lines += [tabulate(bootstrap, headers=["Run", "Metric", "Lower 95%", "Upper 95%", "Valid draws"],
                       tablefmt="github", disable_numparse=True), "",
              "### Deflated Sharpe ratio", ""]
    dsr = data["deflated_sharpe"]
    lines += [f"Trials **{dsr['trials']}**, daily Sharpe hurdle **{dsr['hurdle_sharpe_daily']:.6f}**.", "",
              table([(name, {"DSR": probability}) for name, probability in dsr["probability"].items()], ("DSR",)),
              "", "## Candidate funnel and pattern database", ""]
    funnel = data["funnel"]
    funnel_columns = tuple(sorted(set().union(*(counts.keys() for counts in funnel.values()))))
    lines += [table([(symbol, {key: counts.get(key, 0) for key in funnel_columns}) for symbol, counts in funnel.items()],
                    funnel_columns, "Symbol"), "",
              f"Parquet and SQLite have {patterns['setups']} setups with one row per ID, including every geometric "
              "candidate that passes the stop, minimum R:R and tensor-history checks. Standalone E1/E2/E3 outcomes "
              "are per-setup counterfactual replays with their own 1,000 USDT capital. The portfolio outcome flag and "
              "reason separately identify actual macro E1 fills.", "",
              f"The NPZ stores setup IDs in Parquet order, eight channel names and a "
              f"float32 tensor of shape **({patterns['setups']}, 30, 8)**. Features and tensor windows end at the "
              "signal close. Fill time and intrabar exit time identify the containing 15m bar because input data has "
              "bar-level granularity. Close exits use the exchange candle close timestamp. Missing outcomes on unfilled "
              "rows are null.", "", "| File | SHA-256 |", "|---|---|"]
    lines += [f"| {name} | {value} |" for name, value in patterns["sha256"].items()]
    lines += ["", f"Processed input manifest SHA-256: {data['input_manifest_sha256']}.",
              "", "## Simulation conventions", "",
              "- Passive B0 holds BTC and B1 starts 50/50 BTC and ETH with a 1% collateral reserve. Both are USDⓈ-M "
              "long benchmarks with taker fees, slippage and funding. Their holdings drift, with proportional trims "
              "when funding would exhaust collateral.",
              "- The 4H EMA trend first becomes available after 200 complete 4H bars. Every pivot stays invisible "
              "until the right confirmation candle closes. Classic levels use the midpoint of the first eligible "
              "opposite-color close/open seam straddling the pivot. Breakout flips use the crossed swing price. "
              "Zones extend 0.05 ATR from the center and expire on their first later overlapping wick.",
              "- A decisive close crosses the swing by 0.05 ATR with a body of at least 1.2 ATR. The latest confirmed "
              "opposite pivot anchors the impulse leg. A setup requires a side-matched fresh level inside the "
              "retracement band and an outer 1H stop beyond the zone edge, with 15m swing plus 0.5 ATR as the fallback. "
              "Setups outside 0.6%–3.5% stop distance or below 1.1 planned R are rejected.",
              "- E1, E2 and E3 share every admitted entry timestamp, price and size. Admission requires the symbol "
              "to be flat across all three portfolios. The size uses the smallest available risk and cap budget "
              "across the three. This keeps exit comparisons on the same cohort.",
              "- Entries activate from the next 15m open and expire after 16 bars. Every bar-open cross or equality "
              "cancels a pending Post-Only entry. Entry and TP limits require 2 bps trade-through at the posted price. "
              "Stops win an ambiguous bar, including an entry and its stop. A new entry waits until the following bar "
              "for favorable TP credit. A gapped stop uses the worse opening price before slippage.",
              "- Positions already open at the UTC settlement boundary receive historical funding at mark-open notional. "
              "Reported source clock offsets remain in the funding cache. Maker and taker fees are charged per fill. "
              "Isolated liquidation checks use mark-price OHLC and a fixed 0.5% maintenance fraction. If an opening "
              "mark has already breached liquidation, the simulation liquidates at the executable opening price. "
              "An isolated liquidation loss is limited to the isolated collateral.",
              "- Entry capital is reserved and capped to 1× marked portfolio equity, with headroom through active stop "
              "prices. Open and close snapshot breaches force de-risking at the corresponding executable price. "
              "A gap or an unobserved intrabar path can cross the limit between snapshots. Maximum post-action "
              "close leverage is recorded. Missing mark bars block execution, with the last observed mark carried "
              "solely for account valuation.",
              "- E1 uses the impulse extreme and a 48-bar time stop. E2 takes half at the impulse extreme, immediately "
              "moves the runner stop by the 8 bps breakeven buffer, and uses the 2R target when it remains beyond TP1. "
              "Its 3 ATR runner trail ratchets after each close and applies from the next bar. It has a 96-bar time stop. "
              "E3 uses 1.5R and a 48-bar time stop. When TP1 and the new runner stop overlap, the runner exits at its "
              "stop before any TP2 credit.",
              "", "Data and execution audit: see the companion standalone data-quality and test reports."]
    return "\n".join(lines)
