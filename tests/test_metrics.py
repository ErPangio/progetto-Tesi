from engine.backtester import run_backtest
from engine.metrics import win_rate, win_rate_gross, n_trades, avg_duration, max_drawdown, max_drawdown_pct, sharpe
import math

def test_win_rates_on_four_trades():
    prices = [100, 100, 101, 101, 105, 105, 107, 107, 104]
    positions = [0, 1, 0, 1, 0, 1, 0, 1, 0]
    r = run_backtest(prices, positions, "fixed", 10, 10_000, 1)

    assert win_rate(r.trades) == 0.25
    assert win_rate_gross(r.trades) == 0.75
    assert r.balance[-1] == 9960


def test_win_rate_without_trades_is_undefined():
    assert win_rate([]) is None
    assert win_rate_gross([]) is None


def test_n_trades_and_avg_duration_on_four_trades():
    prices = [100, 100, 101, 101, 105, 105, 107, 107, 104]
    positions = [0, 1, 0, 1, 0, 1, 0, 1, 0]
    r = run_backtest(prices, positions, "fixed", 10, 10_000, 1)

    assert n_trades(r.trades) == 4
    assert avg_duration(r.trades) == 1


def test_n_trades_and_avg_duration_with_inversion_and_open_position():
    prices = [100, 104, 102, 108, 106, 110]
    positions = [0, 1, 1, -1, -1, -1]
    r = run_backtest(prices, positions, "fixed", 10, 10_000, 1)

    assert n_trades(r.trades) == 2
    assert avg_duration(r.trades) == 2


def test_avg_duration_without_trades_is_undefined():
    assert n_trades([]) == 0
    assert avg_duration([]) is None


def test_max_drawdown_with_inversion_and_open_position():
    prices = [100, 104, 102, 108, 106, 110]
    positions = [0, 1, 1, -1, -1, -1]
    r = run_backtest(prices, positions, "fixed", 10, 10_000, 1)

    assert max_drawdown(r.equity) == 60
    assert math.isclose(max_drawdown_pct(r.equity), 0.5976, abs_tol=1e-4)


def test_max_drawdown_on_four_trades():
    prices = [100, 100, 101, 101, 105, 105, 107, 107, 104]
    positions = [0, 1, 0, 1, 0, 1, 0, 1, 0]
    r = run_backtest(prices, positions, "fixed", 10, 10_000, 1)

    assert max_drawdown(r.equity) == 50
    assert math.isclose(max_drawdown_pct(r.equity), 0.4995, abs_tol=1e-4)


def test_max_drawdown_is_zero_without_trades():
    assert max_drawdown([10_000.0, 10_000.0, 10_000.0]) == 0
    assert max_drawdown_pct([10_000.0, 10_000.0, 10_000.0]) == 0


def test_sharpe_on_hand_series():
    equity = [100, 110, 99, 108.9]
    assert math.isclose(sharpe(equity, periods_per_year=4), 0.5774, abs_tol=1e-4)


def test_sharpe_with_risk_free_rate():
    equity = [100, 110, 99, 108.9]
    assert math.isclose(sharpe(equity, periods_per_year=4, risk_free_rate=0.02), 0.4907, abs_tol=1e-4)


def test_sharpe_undefined_cases():
    assert sharpe([10_000.0] * 5) is None
    assert sharpe([10_000.0, 10_010.0]) is None
    assert sharpe([]) is None


def test_constant_series_without_trades_has_flat_equity_and_undefined_metrics():
    r = run_backtest([100.0] * 6, [0] * 6, "fixed", 1)

    assert r.equity == [100_000.0] * 6
    assert n_trades(r.trades) == 0
    assert max_drawdown(r.equity) == 0
    assert max_drawdown_pct(r.equity) == 0
    assert win_rate(r.trades) is None      # 0 operazioni: 0 ÷ 0 non è definito
    assert sharpe(r.equity) is None        # dev. std. 0: 0 ÷ 0 non è definito