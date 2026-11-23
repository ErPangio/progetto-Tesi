import pandas as pd
import pytest

from engine.loader import load_prices

HEADER = "timestamp,open,high,low,close,volume\n"
ASCENDING = (
    "2026-01-02,10.0,11.0,9.0,10.5,100\n"
    "2026-01-05,10.5,12.0,10.0,11.0,\n"
    "2026-01-06,11.0,12.5,10.5,12.0,300\n"
)


def write_csv(tmp_path, body, header=HEADER):
    path = tmp_path / "prices.csv"
    path.write_text(header + body, encoding="utf-8")
    return path


def test_loads_all_rows_in_order(tmp_path):
    df = load_prices(write_csv(tmp_path, ASCENDING))
    assert len(df) == 3
    assert df["timestamp"].tolist() == [
        pd.Timestamp("2026-01-02"),
        pd.Timestamp("2026-01-05"),
        pd.Timestamp("2026-01-06"),
    ]


def test_columns_are_in_standard_order(tmp_path):
    df = load_prices(write_csv(tmp_path, ASCENDING))
    assert list(df.columns) == ["timestamp", "open", "high", "low", "close", "volume"]


def test_empty_cell_becomes_nan(tmp_path):
    df = load_prices(write_csv(tmp_path, ASCENDING))
    assert df["volume"].isna().tolist() == [False, True, False]


def test_only_required_columns_are_enough(tmp_path):
    df = load_prices(write_csv(tmp_path, "2026-01-02,10.5\n2026-01-05,11.0\n", header="timestamp,close\n"))
    assert list(df.columns) == ["timestamp", "close"]


def test_intraday_timestamps_are_accepted(tmp_path):
    body = "2026-01-02 09:30:00,10.5\n2026-01-02 09:31:00,10.6\n"
    df = load_prices(write_csv(tmp_path, body, header="timestamp,close\n"))
    assert df["timestamp"].iloc[1] == pd.Timestamp("2026-01-02 09:31:00")


def test_last_n_keeps_the_most_recent_rows(tmp_path):
    df = load_prices(write_csv(tmp_path, ASCENDING), last_n=2)
    assert len(df) == 2
    assert df["timestamp"].iloc[0] == pd.Timestamp("2026-01-05")
    assert df["timestamp"].iloc[-1] == pd.Timestamp("2026-01-06")
    assert df.index.tolist() == [0, 1]


def test_descending_timestamps_are_rejected(tmp_path):
    descending = "".join(reversed(ASCENDING.splitlines(keepends=True)))
    with pytest.raises(ValueError):
        load_prices(write_csv(tmp_path, descending))


def test_duplicate_timestamps_are_rejected(tmp_path):
    body = "2026-01-02,10.5\n2026-01-02,10.6\n"
    with pytest.raises(ValueError):
        load_prices(write_csv(tmp_path, body, header="timestamp,close\n"))


def test_missing_required_column_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        load_prices(write_csv(tmp_path, "2026-01-02,10.0\n", header="timestamp,open\n"))


def test_unknown_column_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        load_prices(write_csv(tmp_path, "2026-01-02,10.5,10.5\n", header="timestamp,close,adj_close\n"))