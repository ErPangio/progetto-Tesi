import math

from src.engine.indicators import ma, simple_return, volatility, zscore

PRICES = [100, 102, 101, 105, 103, 104]


def same(actual, expected):
    """Stessa lunghezza, None negli stessi posti, numeri uguali a 1e-9."""
    assert len(actual) == len(expected)
    for a, e in zip(actual, expected):
        if e is None:
            assert a is None
        else:
            assert a is not None and math.isclose(a, e, abs_tol=1e-9)


def test_return_by_hand():
    # 102/100-1, 101/102-1, 105/101-1, 103/105-1, 104/103-1
    same(simple_return(PRICES), [None, 0.02, -1 / 102, 4 / 101, -2 / 105, 1 / 103])


def test_ma_by_hand():
    same(ma(PRICES, 3), [None, None, 101, 308 / 3, 103, 104])


def test_zscore_by_hand():
    # barra 3: finestra 102, 101, 105; media 308/3; dev. std. (N-1) = sqrt(13/3)
    z3 = (105 - 308 / 3) / math.sqrt(13 / 3)
    same(zscore(PRICES, 3), [None, None, 0, z3, 0, 0])


def test_volatility_by_hand():
    # barra 3: rendimenti 0.02, -1/102, 4/101 -> dev. std. (N-1) = 0.0248788
    same(volatility(PRICES, 3)[:4], [None, None, None, 0.024878798886846])


def test_volatility_first_defined_bar_is_index_window():
    v = volatility(PRICES, 3)
    assert [i for i, x in enumerate(v) if x is not None] == [3, 4, 5]


def test_constant_series_has_no_zscore():
    assert zscore([5, 5, 5, 5], 3) == [None, None, None, None]


def test_none_makes_the_window_undefined():
    assert ma([1, None, 3, 4], 2) == [None, None, None, 3.5]


def test_window_longer_than_series_is_all_undefined():
    prices = [100, 102, 101]
    for indicator in (ma, zscore, volatility):
        assert indicator(prices, 5) == [None, None, None]