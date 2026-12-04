import pandas as pd
import pytest

from src.dsl.errors import DSLError
from src.dsl.parser import parse_strategy
from engine.baselines import always_long, always_short, ma_cross, mean_reversion, total_pnl
from engine.interpreter import run

CONFLITTO = """STRATEGY Conflitto
WHEN hl < 98
THEN LONG
WHEN hl > 104
THEN SHORT
EXIT WHEN hl > 103
SIZE fixed(1)
"""

# (high, low, close) delle 6 barre del passo 7.2
BARS = [(101, 99, 100), (102, 97, 99), (104, 98, 103), (100, 97, 99), (106, 96, 101), (102, 100, 101)]


def ohlc(bars):
    return pd.DataFrame({
        "high": [b[0] for b in bars], "low": [b[1] for b in bars], "close": [b[2] for b in bars],
    })


def closes(prices):
    return pd.DataFrame({"close": prices})


def positions(source, df):
    return run(parse_strategy(source), df).positions


# --- Esempio a mano del passo 7.2: conflitto, hl in entrata e in uscita ---

def test_conflict_example_positions_pnl_and_warning():
    df = ohlc(BARS)
    result = run(parse_strategy(CONFLITTO), df)
    assert result.positions == [0, 1, 0, 1, 0, 0]
    assert result.conflicts == [4]
    assert total_pnl(df["close"].tolist(), result.positions) == 6


def test_hl_exit_triggers_on_high_while_price_would_not():
    # barra 2: close = 103 non supera 103, ma high = 104 sì
    df = ohlc(BARS)
    with_hl = "STRATEGY X\nWHEN hl < 98\nTHEN LONG\nEXIT WHEN hl > 103\nSIZE fixed(1)\n"
    with_price = "STRATEGY X\nWHEN hl < 98\nTHEN LONG\nEXIT WHEN price > 103\nSIZE fixed(1)\n"
    assert positions(with_hl, df)[2] == 0
    assert positions(with_price, df)[2] == 1


def test_hl_on_the_right_is_flipped():
    # 98 > hl equivale a hl < 98, cioè low < 98
    df = ohlc(BARS)
    left = "STRATEGY X\nWHEN hl < 98\nTHEN LONG\nSIZE fixed(1)\n"
    right = "STRATEGY X\nWHEN 98 > hl\nTHEN LONG\nSIZE fixed(1)\n"
    assert positions(left, df) == positions(right, df)


# --- Regole di stato ---

def test_entry_wins_over_exit_when_both_are_true():
    # prezzi 100,102,101,105,103: l'uscita (price > 104) sta dentro l'entrata (price > 101)
    source = "STRATEGY X\nWHEN price > 101\nTHEN LONG\nEXIT WHEN price > 104\nSIZE fixed(1)\n"
    df = closes([100, 102, 101, 105, 103])
    assert positions(source, df) == [0, 1, 1, 1, 1]
    assert total_pnl(df["close"].tolist(), positions(source, df)) == 1


def test_direct_reversal_long_to_short():
    source = ("STRATEGY X\nWHEN price > 101\nTHEN LONG\n"
              "WHEN price < 100\nTHEN SHORT\nSIZE fixed(1)\n")
    assert positions(source, closes([100, 102, 99, 99.5])) == [0, 1, -1, -1]


def test_undefined_values_make_the_condition_false():
    # ma(3) non è definita alle prime due barre: nessuna entrata, resta FLAT
    source = "STRATEGY X\nWHEN price.ma(3) > 0\nTHEN LONG\nSIZE fixed(1)\n"
    assert positions(source, closes([1, 2, 3, 4])) == [0, 0, 1, 1]


def test_exit_does_nothing_when_flat():
    source = "STRATEGY X\nWHEN price > 100\nTHEN LONG\nEXIT WHEN price < 99\nSIZE fixed(1)\n"
    assert positions(source, closes([98, 97, 101, 98])) == [0, 0, 1, 0]


def test_missing_column_is_a_clear_error():
    source = "STRATEGY X\nWHEN hl < 98\nTHEN LONG\nSIZE fixed(1)\n"
    with pytest.raises(DSLError, match="high|low"):
        run(parse_strategy(source), closes([100, 99]))


# --- Equivalenza con le baseline sui dati reali (anticipo del 9.4) ---

@pytest.fixture(scope="module")
def gold():
    return pd.read_csv("data/gold_daily.csv")


def example(name):
    with open(f"strategy/examples/{name}.strategy", encoding="utf-8") as f:
        return f.read()


def test_mean_reversion_matches_baseline(gold):
    expected = mean_reversion(gold["close"].tolist(), 10, 2.0, 0.5)
    assert positions(example("mean_reversion"), gold) == expected


def test_moving_average_cross_matches_baseline(gold):
    expected = ma_cross(gold["close"].tolist(), 10, 30)
    assert positions(example("moving_average_cross"), gold) == expected

def test_always_long_matches_baseline(gold):
    assert positions(example("always_long"), gold) == always_long(gold["close"].tolist())


def test_always_short_matches_baseline(gold):
    assert positions(example("always_short"), gold) == always_short(gold["close"].tolist())



def test_window_longer_than_series_never_triggers():
    # ma(5) su 3 barre non è mai definita: la condizione è sempre falsa
    source = "STRATEGY X\nWHEN price.ma(5) > 0\nTHEN LONG\nSIZE fixed(1)\n"
    assert positions(source, closes([1, 2, 3])) == [0, 0, 0]


def test_constant_series_never_triggers_zscore():
    # prezzi tutti uguali: dev. std. 0, zscore non definito, nessuna entrata
    source = "STRATEGY X\nWHEN price.zscore(3) < -1\nTHEN LONG\nSIZE fixed(1)\n"
    assert positions(source, closes([100] * 6)) == [0] * 6