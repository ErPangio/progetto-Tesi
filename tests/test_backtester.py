import math

from engine.backtester import run_backtest
from engine.baselines import always_long, total_pnl


def same(a, b, tol=1e-9):
    return len(a) == len(b) and all(math.isclose(x, y, abs_tol=tol) for x, y in zip(a, b))


def test_inversion_and_open_position_at_end():
    prices = [100, 104, 102, 108, 106, 110]
    positions = [0, 1, 1, -1, -1, -1]
    r = run_backtest(prices, positions, "fixed", 10, 10_000, 1)

    assert same(r.gains, [0, 0, -20, 60, 20, -40])
    assert same(r.costs, [0, 0, 0, 20, 0, 20])
    assert same(r.equity, [10000, 10000, 9980, 10020, 10040, 9980])
    assert r.balance[-1] == 9980
    assert len(r.trades) == 2
    assert r.trades[1].closed_at_end
    assert math.isclose(r.total_return, -0.002)

def test_fixed_always_long_matches_baseline():
    prices = [100, 102, 101, 105, 103]
    positions = always_long(prices)
    r = run_backtest(prices, positions, "fixed", 1, 100_000)

    assert same(r.equity, [100_000, 100_002, 100_001, 100_005, 100_003])
    assert math.isclose(r.equity[-1], 100_000 + total_pnl(prices, positions))
    assert len(r.trades) == 1
    assert r.trades[0].closed_at_end


def test_percent_inversion_uses_updated_balance():
    prices = [100, 102, 101, 105, 103, 104]
    positions = [0, 1, 1, -1, -1, 0]
    r = run_backtest(prices, positions, "percent", 2, 100_000, 0.5)

    assert same(r.quantities, [0, 19.6078, 19.6078, 19.0551, 19.0551, 0], tol=1e-4)
    assert same(r.gains, [0, 0, -19.61, 78.43, 38.11, -19.06], tol=0.01)
    assert same(r.costs, [0, 0, 0, 19.61, 0, 19.06], tol=0.01)
    assert same(r.balance, [100_000, 100_000, 100_000, 100_039.22, 100_039.22, 100_039.22], tol=0.01)
    assert same(r.equity, [100_000, 100_000, 99_980.39, 100_039.22, 100_077.33, 100_039.22], tol=0.01)
    assert len(r.trades) == 2
    assert not r.trades[1].closed_at_end


def test_no_trades():
    prices = [100, 102, 101]
    r = run_backtest(prices, [0, 0, 0], "fixed", 1, 100_000, 1)

    assert same(r.gains, [0, 0, 0])
    assert same(r.equity, [100_000, 100_000, 100_000])
    assert r.trades == []