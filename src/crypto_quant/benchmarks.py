"""Passive USD-M benchmarks with initial weights and collateral-preserving trims."""
from collections import Counter

import numpy as np
import pandas as pd

from .engine import Replay, funding_pnl


def passive(tape, symbols, config):
    capital = config.capital
    entry_ref = np.array([tape.fields[symbol][0][0] for symbol in symbols])
    entry_price = entry_ref * (1 + config.stop_slippage)
    marks = np.stack([pd.Series(tape.fields[symbol][7]).ffill().to_numpy() for symbol in symbols])
    open_marks = np.stack([tape.fields[symbol][4] for symbol in symbols])
    opens = np.stack([tape.fields[symbol][0] for symbol in symbols])
    rates = np.stack([tape.fields[symbol][8] for symbol in symbols])
    n = len(tape.times)
    equity, gross_equity, exposure = (np.empty(n) for _ in range(3))

    # Hold a fixed 1% collateral reserve for scheduled funding. Equal weight is at inception.
    qty = capital * 0.99 / len(symbols) / entry_price / (1 + config.taker_fee)
    initial_qty = qty.copy()
    fee = qty * entry_price * config.taker_fee
    slip = qty * (entry_price - entry_ref)
    cash = capital - np.sum(qty * entry_price + fee)
    funding = np.zeros(len(symbols))
    gross_price = np.zeros(len(symbols))
    trims = 0
    peak_leverage = 0.0

    def mark_slice(start, end):
        nonlocal peak_leverage
        if start >= end:
            return
        exposure[start:end] = qty @ marks[:, start:end]
        equity[start:end] = cash + exposure[start:end]
        gross_equity[start:end] = equity[start:end] + np.sum(fee + slip - funding)
        peak_leverage = max(peak_leverage, float(np.max(exposure[start:end] / equity[start:end])))

    def settle_exit(qty_to_exit, reference):
        nonlocal cash
        price = reference * (1 - config.stop_slippage)
        fees = qty_to_exit * price * config.taker_fee
        fee[:] += fees
        slip[:] += qty_to_exit * (reference - price)
        gross_price[:] += qty_to_exit * (reference - entry_ref)
        cash += np.sum(qty_to_exit * price - fees)
        qty[:] -= qty_to_exit

    previous = 0
    for index in np.flatnonzero(np.any(rates != 0, axis=0)):
        if index == 0:
            continue
        mark_slice(previous, index)
        flow = funding_pnl(1, qty, open_marks[:, index], rates[:, index])
        funding += flow
        cash += float(flow.sum())
        if cash < 0:
            reference = opens[:, index]
            proceeds = float(np.dot(qty, reference) * (1 - config.stop_slippage) * (1 - config.taker_fee))
            if proceeds <= -cash:
                raise ValueError("Passive benchmark could not restore its collateral cap")
            settle_exit(qty * (-cash / proceeds), reference)
            trims += 1
        previous = index
    mark_slice(previous, n)
    end_reference = np.array([tape.fields[symbol][3][-1] for symbol in symbols])
    settle_exit(qty.copy(), end_reference)
    equity[-1] = cash
    gross_equity[-1] = cash + np.sum(fee + slip - funding)
    trades = []
    for j, symbol in enumerate(symbols):
        trade_id = f"passive-{symbol}"
        net = gross_price[j] + funding[j] - fee[j] - slip[j]
        trades.append({
            "setup_id": trade_id, "trade_id": trade_id, "symbol": symbol, "side": "long",
            "signal_ms": int(tape.times[0]), "fill_ms": int(tape.times[0]), "exit_ms": int(tape.times[-1]),
            "filled": True, "exit_reason": "end_of_development", "exit_phase": "close",
            "net_pnl_usdt": float(net), "net_r_multiple": None, "gross_pnl_usdt": float(gross_price[j]),
            "funding_pnl": float(funding[j]), "maker_fees": 0, "taker_fees": float(fee[j]),
            "slippage_cost": float(slip[j]), "insurance_credit": 0, "holding_bars": n,
            "entry_notional": float(initial_qty[j] * entry_ref[j]),
        })
    if not np.isclose(cash, capital + sum(row["net_pnl_usdt"] for row in trades), atol=1e-7):
        raise AssertionError("Passive benchmark failed PnL reconciliation")
    return Replay(capital, tape.times, equity, gross_equity, exposure, {}, trades,
                  Counter(setups=len(symbols), filled=len(symbols), collateral_trims=trims), peak_leverage)
