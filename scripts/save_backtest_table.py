"""Backtest di tutte le strategie di una cartella.
Uso (dalla cartella principale): python -m scripts.save_backtest_table file.csv cartella [ultime_n]"""
import sys
from pathlib import Path

import pandas as pd
from lark import UnexpectedInput

from engine import metrics
from engine.backtester import run_backtest
from engine.interpreter import run
from engine.loader import load_prices
from src.dsl.errors import DSLError
from src.dsl.parser import parse_strategy
from src.dsl.validator import validate

CAPITAL = 100_000.0
COST_POINTS = 0.0
POINT_VALUE = 1.0
PERIODS_PER_YEAR = 252


def backtest_file(path, df):
    strategy = parse_strategy(path.read_text(encoding="utf-8"))
    errors = validate(strategy)
    if errors:
        raise DSLError(str(errors[0]))
    positions = run(strategy, df).positions
    r = run_backtest(df["close"].tolist(), positions, strategy.sizing.kind, strategy.sizing.value,
                     CAPITAL, COST_POINTS, POINT_VALUE)
    return {
        "strategy": strategy.name,
        "trades": metrics.n_trades(r.trades),
        "final_equity": round(r.equity[-1], 2),
        "return_pct": round(100 * r.total_return, 4),
        "max_drawdown": metrics.max_drawdown(r.equity),
        "max_drawdown_pct": metrics.max_drawdown_pct(r.equity),
        "win_rate": metrics.win_rate(r.trades),
        "win_rate_gross": metrics.win_rate_gross(r.trades),
        "avg_duration": metrics.avg_duration(r.trades),
        "sharpe": metrics.sharpe(r.equity, PERIODS_PER_YEAR),
    }


data_path = sys.argv[1]
folder = Path(sys.argv[2])
last_n = int(sys.argv[3]) if len(sys.argv) > 3 else None
df = load_prices(data_path, last_n=last_n)

rows = []
for path in sorted(folder.glob("*.strategy")):
    try:
        rows.append(backtest_file(path, df))
    except (UnexpectedInput, DSLError) as e:
        print(f"{path.name}: saltata ({type(e).__name__})")

summary = pd.DataFrame(rows).round(4)
out_dir = Path("results")
out_dir.mkdir(exist_ok=True)
summary.to_csv(out_dir / "backtest_summary.csv", index=False)
print(summary.to_string(index=False))