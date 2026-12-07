import numpy as np

from crypto_quant.snr_structure import LevelBook, classic_price, confirmed_pivots


def test_pivot_only_visible_at_confirming_close():
    high = np.array([1, 3, 7, 6, 5, 4])
    low = high - 1
    for n in range(1, 5):
        assert all(pivot.index != 2 for group in confirmed_pivots(high[:n], low[:n], 2).values() for pivot in group)
    confirmed = confirmed_pivots(high[:5], low[:5], 2)
    assert [(pivot.index, pivot.confirm_idx, pivot.side, pivot.price) for pivot in confirmed[4]] == [(2, 4, -1, 7)]


def test_tied_or_missing_windows_do_not_confirm():
    high = [0, 1, 2, 2, 1, np.nan, 4, 1]
    assert confirmed_pivots(high, high, 2) == {}


def test_classic_seam_only_uses_candles_inside_confirmation_window():
    high = [11, 10, 9, 11, 12]
    low = [8, 8, 6, 7, 8]
    pivot = confirmed_pivots(high, low, 2)[4][0]
    assert classic_price(pivot, [9, 9, 8, 7.2, 9], [10, 8, 7, 9, 11]) == 7.1


def test_wick_invalidates_freshness_only_after_creation_bar():
    book = LevelBook(audit=True)
    book.add(8, 100, 0.2, 1, "BO", "15m")
    book.observe(8, 99, 105)
    assert book.nearest_fresh(1, 98, 103).fresh
    book.observe(9, 100.21, 105)
    assert book.nearest_fresh(1, 98, 103).fresh
    book.observe(10, 100.2, 105)
    assert book.nearest_fresh(1, 98, 103) is None
    assert not book.levels[0].fresh
    assert book.events[-1] == (10, "stale", 0)
