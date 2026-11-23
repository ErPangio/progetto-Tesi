"""Applica le baseline a un CSV nel formato standard. Uso: python run_baselines.py file.csv [ultime_n] [seed]"""
import sys

from engine.baselines import always_long, always_short, coin_flip, total_pnl, moving_average, zscore, mean_reversion, ma_cross
from engine.loader import load_prices

path = sys.argv[1]
seed = int(sys.argv[2]) if len(sys.argv) > 2 else 42
last_n = int(sys.argv[3]) if len(sys.argv) > 3 else None

df = load_prices(path, last_n=last_n)
prices = df["close"].tolist()

print(f"barre: {len(prices)}  dal {df['timestamp'].iloc[0].date()} al {df['timestamp'].iloc[-1].date()}")
print(f"primo close: {prices[0]}  ultimo close: {prices[-1]}")
strategies = [
    ("AlwaysLong", always_long(prices)),
    ("AlwaysShort", always_short(prices)),
    ("CoinFlip", coin_flip(prices, seed)),
    ("MeanReversion", mean_reversion(prices, 10, 2.0, 0.5)),
    ("MACross(10,30)", ma_cross(prices, 10, 30))
]

for name, positions in strategies:
    print(f"{name:14} LONG: {positions.count(1):3}  SHORT: {positions.count(-1):3} FLAT: {positions.count(0):3}  P&L totale: {total_pnl(prices, positions):+.1f}")
print(f"controllo: ultimo - primo = {prices[-1] - prices[0]:+.1f}")

def fmt(x):
    return "-" if x is None else f"{x:.3f}"

n = 10 #aggiorna questo per cambiare la finestra della media mobile e dello z-score

ma = moving_average(prices, n)
z = zscore(prices, n)
""""
print(f"{'i':>2} {'prezzo':>8} {f'MA({n})':>8} {f'z({n})':>8}")
for i, (p, m, s) in enumerate(zip(prices, ma, z)):
    print(f"{i:>2} {p:>8.2f} {fmt(m):>8} {fmt(s):>8}")
"""

