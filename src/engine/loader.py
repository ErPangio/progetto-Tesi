from pathlib import Path

import pandas as pd

REQUIRED = ["timestamp", "close"]
OPTIONAL = ["open", "high", "low", "volume"]
COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]


def load_prices(path: str | Path, last_n: int | None = None) -> pd.DataFrame:
    """Legge un CSV nel formato standard del progetto (vedi README)."""
    df = pd.read_csv(path)

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"{path}: colonne obbligatorie mancanti: {missing}")
    unknown = [c for c in df.columns if c not in REQUIRED + OPTIONAL]
    if unknown:
        raise ValueError(f"{path}: colonne non previste dal formato standard: {unknown}")

    df["timestamp"] = pd.to_datetime(df["timestamp"], format="ISO8601")
    if df["timestamp"].duplicated().any():
        raise ValueError(f"{path}: ci sono timestamp duplicati")
    if not df["timestamp"].is_monotonic_increasing:
        raise ValueError(f"{path}: i timestamp devono essere in ordine crescente (dal più vecchio al più recente)")

    df = df[[c for c in COLUMNS if c in df.columns]]
    if last_n is not None:
        df = df.tail(last_n).reset_index(drop=True)
    return df