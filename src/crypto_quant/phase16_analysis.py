"""Regime attribution and entry-date diagnostics on the sealed development tape."""
from collections import Counter
import numpy as np
import pandas as pd

from .analytics import DAY_MS, trade_metrics
from .regime_detector import REPORT_STATES


def regime_distribution(daily):
    """Label close-date slices and measure run length clipped at each slice edge."""
    times = pd.to_datetime(daily.close_ms, unit="ms", utc=True)
    labels = daily.regime.to_numpy()
    changes = np.r_[False, labels[1:] != labels[:-1]]
    groups = {"all": np.ones(len(labels), dtype=bool)}
    groups.update({str(year): times.dt.year.eq(year).to_numpy() for year in range(2020, 2025)})
    groups["2023_Jun_Aug"] = ((times >= "2023-06-01") & (times < "2023-09-01")).to_numpy()
    groups["2023_Apr_Oct15"] = ((times >= "2023-04-01") & (times < "2023-10-16")).to_numpy()
    result = {}
    for label, mask in groups.items():
        observed = labels[mask]
        if not len(observed):
            continue
        edges = np.flatnonzero(np.r_[True, observed[1:] != observed[:-1], True])
        first = edges[:-1]
        lengths = np.diff(edges)
        states = {}
        for state in REPORT_STATES:
            selected = observed == state
            runs = lengths[observed[first] == state]
            states[state.name] = {"days": int(selected.sum()), "fraction": float(selected.mean()),
                                  "mean_days_per_run": float(runs.mean()) if len(runs) else None,
                                  "transitions_into": int(np.sum(mask & changes & (labels == state)))}
        result[label] = {"days": len(observed), "transitions": int(changes[mask].sum()), "states": states}
    return result


def stratify(run, detail, labels):
    buckets = {state: [] for state in REPORT_STATES}
    for row in run.trades:
        # Phase 1.5 passive references store fill_ms but no numerical open index.
        idx = np.searchsorted(run.times, row["fill_ms"])
        buckets[int(labels[row["symbol"]][idx])].append(row)
    results = {}
    for state in REPORT_STATES:
        selected = buckets[state]
        row = trade_metrics(selected)
        long = short = marked = settled = 0.0
        for symbol, (pnl, funding, weights) in detail.items():
            mask = labels[symbol] == state
            gross = weights[mask]
            long += float(np.maximum(0, gross).sum() / len(run.times))
            short += float(-np.minimum(0, gross).sum() / len(run.times))
            marked += float(pnl[mask].sum())
            settled += float(funding[mask].sum())
        row.update({
            "episode_funding": sum(t["funding_pnl"] for t in selected),
            "long_closed": sum(t["side"] == "long" for t in selected),
            "short_closed": sum(t["side"] == "short" for t in selected),
            "long_episode_pnl": sum(t["net_pnl_usdt"] for t in selected if t["side"] == "long"),
            "short_episode_pnl": sum(t["net_pnl_usdt"] for t in selected if t["side"] == "short"),
            "period_net_pnl": marked, "period_funding": settled, "long_exposure": long, "short_exposure": short,
            "episode_exit_reasons": dict(sorted(Counter(t.get("exit_reason", "terminal_proxy_valuation")
                                                       for t in selected).items())),
        })
        results[state.name] = row
    totals = sum(row["period_net_pnl"] for row in results.values())
    settled = sum(row["period_funding"] for row in results.values())
    if not np.isclose(totals, run.equity[-1] - run.capital, atol=1e-7, rtol=1e-10):
        raise AssertionError("Regime-period marked results failed reconciliation")
    if not np.isclose(settled, sum(t["funding_pnl"] for t in run.trades), atol=1e-7, rtol=1e-10):
        raise AssertionError("Regime-period funding totals failed reconciliation")
    return results


def distribution(returns):
    values = np.asarray(returns)
    return {"windows": len(values), "positive_fraction": float(np.mean(values > 0)),
            "median": float(np.median(values)), "p05": float(np.quantile(values, 0.05)),
            "worst": float(np.min(values))} if len(values) else {
        "windows": 0, "positive_fraction": None, "median": None, "p05": None, "worst": None,
    }


def rolling_windows(run, horizons=(90, 180, 365)):
    dates = run.times // DAY_MS
    closing = run.equity[np.r_[dates[:-1] != dates[1:], True]]
    levels = np.r_[run.capital, closing]
    return {horizon: distribution(levels[horizon:] / levels[:-horizon] - 1) for horizon in horizons}
