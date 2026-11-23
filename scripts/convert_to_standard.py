"""Converte il CSV scaricato (Date,Open,High,Low,Close,Adj Close,Volume) nel formato standard."""
import sys

import pandas as pd

src, dst = sys.argv[1], sys.argv[2]
df = pd.read_csv(src, na_values=["-"])
df = df.rename(columns={"Date": "timestamp", "Open": "open", "High": "high", "Low": "low", "Close": "close", "Volume": "volume"})
df["timestamp"] = pd.to_datetime(df["timestamp"], format="%b %d %Y")
df = df.sort_values("timestamp")
df = df[["timestamp", "open", "high", "low", "close", "volume"]]
df.to_csv(dst, index=False, date_format="%Y-%m-%d")
print(f"scritte {len(df)} righe in {dst}")