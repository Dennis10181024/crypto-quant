"""Standalone Markdown for the one-shot decision and non-decision diagnostics."""
from tabulate import tabulate

from .phase15_report import TITLES, fmt, tab
from .strategies.trend_strategies import T2_LO

EQUITY = ("net_return", "gross_return", "cagr", "mdd", "recovery_days", "underwater_days",
          "sharpe_365", "sortino", "calmar")
TRADING = ("closed_trades", "win_rate", "payoff_ratio", "expectancy_r", "expectancy_usdt", "profit_factor",
           "long_exposure", "short_exposure", "annualized_turnover")
COST = ("gross_pnl_usdt", "taker_fees", "slippage_cost", "funding_pnl", "net_pnl_usdt")


def render(result, trades):
    main, stress = result["main"], result["stress"]
    baseline = main[T2_LO]
    passive = main["B0_BTC_Perp"]
    pilot = stress["pilot"]
    random = result["random"]
    distribution = random["distribution"]
    random_rows = [(f"Random {q}", {key: stats[q] for key, stats in distribution.items()})
                   for q in ("p50", "p90", "p95")]
    observations = (
        f"{fmt(baseline['net_return'], 'net_return')} and {fmt(baseline['expectancy_usdt'])} USDT per trade",
        f"{fmt(stress[20]['net_return'], 'net_return')} and {fmt(stress[20]['expectancy_usdt'])} USDT per trade",
        fmt(baseline["mdd"], "mdd"),
        f"Sharpe {fmt(baseline['sharpe_365'])}, Calmar {fmt(baseline['calmar'])} vs BTC perp {fmt(passive['calmar'])}",
        f"{fmt(baseline['net_return'], 'net_return')} vs {fmt(distribution['net_return']['p50'], 'net_return')}",
        f"{pilot['liquidations']} liquidations, {fmt(pilot['max_gross'], 'max_gross')}, "
        f"{fmt(pilot['min_order_usdt'])} USDT minimum",
    )
    decision = "GO to Phase 3 (24/7 Demo Paper Trading)" if result["verdict"] == "GO" else "NO-GO for Phase 3"
    failed = [name for name, passed in result["gates"].items() if not passed]
    all_rows = [*main.items(), *random_rows]
    lines = [
        "# Phase 2 one-shot out-of-sample report", "", f"**{decision}.**",
        "", f"Primary **{T2_LO}**. Frozen OOS interval **{result['start_utc']}** inclusive to "
        f"**{result['end_utc_exclusive']}** exclusive. " +
        ("All six preregistered gates passed." if not failed else "Failed gates are listed below."),
        "", "## Preregistered decision", "",
        tabulate([[i, name, "PASS" if passed else "FAIL", observed]
                  for i, ((name, passed), observed) in enumerate(zip(result["gates"].items(), observations, strict=True), 1)],
                 headers=["Gate", "Requirement", "Result", "Observed"], tablefmt="github", disable_numparse=True),
        "", "## Main OOS performance", "",
        tab(all_rows, EQUITY), "", tab(all_rows, TRADING), "",
        "MDD uses marked 15m equity. Recovery runs from the deepest trough to its previous peak. An unrecovered trough "
        "has no recovery time. Days underwater measures peak to recovery or the end of the test. Sharpe and Sortino use UTC "
        "days and 365-day annualization. Gross keeps booked quantities and removes funding and execution friction. "
        "Turnover is two-way executed notional per average equity-year. One trade is an entire position episode. "
        "R divides net PnL by committed protective-stop risk. The passive and random rows have no strategy R denominator.",
        "", "## Actual Binance Spot versus perpetual execution", "",
    ]
    spot_names = (T2_LO, "T2_Trend4H_LO_Spot", "T2_Trend4H_LO_Spot_BNB")
    comparisons = [(name, {**result["attribution"][name]["all"], **main[name]}) for name in spot_names]
    lines += [tab(comparisons, (*COST, "net_return", "sharpe_365", "mdd")), "",
              "The spot diagnostic replays the same time-stamped primary target directives against official Binance "
              "Spot candle prices. Spot prices, independent fills and stop execution can change realized holdings. "
              "Spot carries zero funding and uses 10 bps slippage with the indicated 10 bps or 7.5 bps fee. "
              "The passive actual spot benchmarks use 10 bps at entry and terminal valuation. Perpetual benchmarks "
              "use the frozen Phase 1.5 methodology.", ""]
    perp_cost = result["attribution"][T2_LO]["all"]
    for name in spot_names[1:]:
        spot_cost = result["attribution"][name]["all"]
        saving = -perp_cost["funding_pnl"]
        extra_fees = spot_cost["taker_fees"] - perp_cost["taker_fees"]
        difference = spot_cost["net_pnl_usdt"] - perp_cost["net_pnl_usdt"]
        lines.append(f"- **{name}** avoided {saving:.4f} USDT in signed net perpetual funding costs. Its realized fees "
                     f"changed by {extra_fees:+.4f} USDT, and net PnL changed by {difference:+.4f} USDT. " +
                     ("Funding savings exceeded the fee change." if saving > extra_fees
                      else "Funding savings fell short of the fee change."))
    lines += ["", f"Frozen directive stream SHA-256 **{result['directive_sha256']}** "
              f"across {result['directive_bar_count']:,} strategy close times.", "",
              "## Calendar years", "",
              "Annual returns and drawdowns use marked portfolio equity. Realized trade and attribution rows use the "
              "closing year. The 2026 row ends at the locked UTC boundary.", ""]
    for year in (2025, 2026):
        rows = [(name, values[year]) for name, values in result["years"].items()]
        lines += [f"### {year}" + (" YTD" if year == 2026 else ""), "",
                  tab(rows, ("net_return", "gross_return", "mdd", "sharpe_365", "closed_trades", "win_rate",
                             "expectancy_usdt", *COST)), ""]
    lines += ["## BTC and ETH attribution", "",
              tab([(f"{name} · {symbol}", row) for name, symbols in result["symbols"].items()
                   for symbol, row in symbols.items()], ("closed_trades", "win_rate", "expectancy_usdt", *COST)), "",
              "Fee and slippage columns are debits shown as positive amounts. Funding is signed. Realized price PnL "
              "uses the same reference prices across the execution-cost decomposition.", "",
              "## Prespecified random control", "",
              tab([(T2_LO, baseline), *random_rows],
                  ("net_return", "sharpe_365", "closed_trades", "long_exposure", "short_exposure", "mean_holding_hours")),
              "", f"Exact plus-one upper-tail Monte Carlo fraction **{random['upper_tail_numerator']}/{random['denominator']} "
              f"= {random['upper_tail']:.8f}**. The primary {'beat' if baseline['net_return'] > distribution['net_return']['p90'] else 'fell at or below'} "
              f"p90 ({fmt(distribution['net_return']['p90'], 'net_return')}). The decision uses p50. "
              "The conditional null preserves observed episode lengths and mean signed weights within symbol, reshuffles "
              "timing and uses scheduled exits. Execution can change realized exposure or holding length.", "",
              "## Stress and pilot", "",
              tab([(f"{k} bps" if isinstance(k, int) else "300 USDT at 10 bps", row) for k, row in stress.items()],
                  ("net_return", "mdd", "sharpe_365", "profit_factor", "expectancy_usdt", "closed_trades",
                   "min_order_usdt", "min_order_skips", "max_gross", "cap_interventions", "liquidations")), "",
              "The order floor covers entries and discretionary adjustments. Protective and forced reduce-only "
              "exits can flatten residual dust. The simulation uses continuous sizes and marked 15m leverage snapshots.", "",
              "### 95% uncertainty intervals", "",
              "2,000 circular moving-block draws with 14 UTC days and matching exit-day trade totals.", "",
              tabulate([[TITLES.get(key, key), fmt(row["lower_95"], key), fmt(row["upper_95"], key), row["valid"]]
                        for key, row in result["bootstrap"].items()],
                       headers=["Metric", "Lower", "Upper", "Valid draws"], tablefmt="github", disable_numparse=True),
              "", "## Trade ledger and demo parity", "",
              f"Median holding time **{fmt(result['median_hours'])} h**, maximum **{fmt(result['max_hours'])} h**, "
              f"and maximum consecutive losses **{result['consecutive_losses']}**. The primary sent "
              f"**{result['total_orders']}** executed orders, including {result['terminal_orders']} terminal "
              f"flatten orders. Excluding terminal flattening, the cadence was **{result['orders_month']:.4f} "
              "orders per average calendar month**.", "",
              tabulate([[row["trade_id"], row["symbol"], row["fill_time_utc"], row["exit_time_utc"], row["exit_reason"],
                         fmt(row["duration_hours"]), fmt(row["net_pnl_usdt"])] for row in trades[:6]],
                       headers=["Trade", "Symbol", "Filled UTC", "Exited UTC", "Exit", "Hours", "Net USDT"],
                       tablefmt="github", disable_numparse=True), "",
              "Intrabar timestamps identify the containing 15m candle. Trade log rows include all closed position episodes "
              "and their fees, slippage, funding and sizes. Demo parity requires closed 4H decisions, execution no earlier "
              "than the next 15m opening, 8h mark-open funding, resting catastrophe stops, gap blocking, "
              "minimum discretionary order notional and reconciled portfolio leverage. This test uses candle-level "
              "executions and modeled exchange minima.", "", "## Provenance", "",
              f"- Phase 1.5 commit **{result['phase15_commit']}**.",
              f"- Phase 2 preregistration SHA-256 **{result['protocol_sha256']}**.",
              f"- Verified input manifest SHA-256 **{result['input_sha256']}**.",
              f"- Full primary trade ledger SHA-256 **{result['trade_ledger_sha256']}**.",
              "- The verified 2024 inputs warm causal indicators. The last 2024 close can issue the opening directive. "
              "Trading, collateral, funding and performance begin inside the registered OOS window. The development "
              "cutoff and default loader remain intact."]
    return "\n".join(lines)
