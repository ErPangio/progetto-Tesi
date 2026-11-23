"""Salva posizioni e P&L di tutte le baseline. Uso: python scripts/save_baseline_table.py file.csv [seed] [ultime_n]"""
import sys
from pathlib import Path

import pandas as pd

from engine.baselines import always_long, always_short, coin_flip, ma_cross, mean_reversion, total_pnl
from engine.loader import load_prices

path = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 42
last_n = int(sys.argv[3]) if len(sys.argv) > 3 else None

df = load_prices(path, last_n=last_n)
prices = df["close"].tolist()

strategies = {
    "AlwaysLong": always_long(prices),
    "AlwaysShort": always_short(prices),
    f"CoinFlip({seed})": coin_flip(prices, seed),
    "MeanReversion(10,2.0,0.5)": mean_reversion(prices, 10, 2.0, 0.5),
    "MACross(10,30)": ma_cross(prices, 10, 30),
}

out_dir = Path("results")
out_dir.mkdir(exist_ok=True)

positions = pd.DataFrame({"timestamp": df["timestamp"], "close": df["close"], **strategies})
positions.to_csv(out_dir / "baselines_positions.csv", index=False, date_format="%Y-%m-%d")

summary = pd.DataFrame(
    [
        {
            "strategy": name,
            "long": pos.count(1),
            "short": pos.count(-1),
            "flat": pos.count(0),
            "pnl": round(total_pnl(prices, pos), 1),
        }
        for name, pos in strategies.items()
    ]
)
summary.to_csv(out_dir / "baselines_summary.csv", index=False)
print(summary.to_string(index=False))