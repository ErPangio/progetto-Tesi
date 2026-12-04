import pandas as pd
import pytest

from engine import metrics
from engine.backtester import run_backtest
from engine.baselines import coin_flip
from engine.interpreter import run
from src.dsl.parser import parse_strategy

EXAMPLES = [
    "always_long", "always_short", "mean_reversion",
    "moving_average_cross", "moving_average_cross_fast", "volatility_spike",
]


@pytest.fixture(scope="module")
def gold():
    return pd.read_csv("data/gold_daily.csv")


def full_run(name, df):
    """Tutta la catena: programma -> posizioni -> backtest -> metriche."""
    with open(f"strategy/examples/{name}.strategy", encoding="utf-8") as f:
        strategy = parse_strategy(f.read())
    positions = run(strategy, df).positions
    r = run_backtest(df["close"].tolist(), positions, strategy.sizing.kind, strategy.sizing.value)
    summary = {
        "n_trades": metrics.n_trades(r.trades),
        "win_rate": metrics.win_rate(r.trades),
        "win_rate_gross": metrics.win_rate_gross(r.trades),
        "avg_duration": metrics.avg_duration(r.trades),
        "max_drawdown": metrics.max_drawdown(r.equity),
        "max_drawdown_pct": metrics.max_drawdown_pct(r.equity),
        "sharpe": metrics.sharpe(r.equity),
    }
    return positions, r, summary


@pytest.mark.parametrize("name", EXAMPLES)
def test_two_identical_runs_give_identical_results(name, gold):
    # posizioni, risultato del backtest (equity, balance, operazioni) e metriche:
    # stessi dati e stesso programma -> stessi valori, bit per bit (confronto con ==)
    assert full_run(name, gold) == full_run(name, gold)


def test_coin_flip_same_seed_gives_same_positions(gold):
    prices = gold["close"].tolist()
    assert coin_flip(prices, 81374) == coin_flip(prices, 81374)


def test_coin_flip_different_seeds_give_different_positions(gold):
    # su 252 barre una coincidenza tra due seed è praticamente impossibile
    prices = gold["close"].tolist()
    assert coin_flip(prices, 81374) != coin_flip(prices, 8)