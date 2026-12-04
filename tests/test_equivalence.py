import math

import pandas as pd
import pytest

from engine.backtester import run_backtest
from engine.baselines import (
    always_long, always_short, ma_cross, mean_reversion,
    pnl_per_interval, total_pnl, volatility_spike,
)
from engine.interpreter import run
from src.dsl.parser import parse_strategy

# (file .strategy, baseline in Python puro con gli stessi parametri del file)
CASES = [
    ("always_long", always_long),
    ("always_short", always_short),
    ("mean_reversion", lambda p: mean_reversion(p, 10, 2.0, 0.5)),
    ("moving_average_cross", lambda p: ma_cross(p, 10, 30)),
    ("moving_average_cross_fast", lambda p: ma_cross(p, 5, 20)),
    ("volatility_spike", lambda p: volatility_spike(p, 20, 0.025)),
]


@pytest.fixture(scope="module")
def gold():
    return pd.read_csv("data/gold_daily.csv")


@pytest.mark.parametrize("name, baseline", CASES)
def test_dsl_and_python_baseline_agree(name, baseline, gold):
    prices = gold["close"].tolist()
    with open(f"strategy/examples/{name}.strategy", encoding="utf-8") as f:
        dsl_positions = run(parse_strategy(f.read()), gold).positions
    python_positions = baseline(prices)

    # 1) stessi segnali: interprete del DSL contro baseline
    assert dsl_positions == python_positions

    # 2) stesso risultato: backtester contro P&L delle baseline.
    # La dimensione è forzata a fixed(1) perché le baseline lavorano a dimensione 1
    # (il sizing percent è verificato a parte, in test_backtester.py).
    r = run_backtest(prices, dsl_positions, "fixed", 1)
    assert math.isclose(r.equity[-1] - r.initial_capital, total_pnl(prices, python_positions), abs_tol=1e-6)
    # e barra per barra, non solo il totale (le baseline contano gli intervalli,
    # uno in meno delle barre: il backtester ha 0 alla prima barra)
    intervals = pnl_per_interval(prices, python_positions)
    assert r.gains[0] == 0
    assert len(r.gains[1:]) == len(intervals)
    for gain, expected in zip(r.gains[1:], intervals):
        assert math.isclose(gain, expected, abs_tol=1e-9)