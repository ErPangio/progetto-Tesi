"""Test di moving_average, zscore, mean_reversion e ma_cross (baseline in Python puro)."""
import math
import random
from pathlib import Path

import pandas as pd
import pytest

from engine.baselines import ma_cross, mean_reversion, moving_average, total_pnl, zscore
from engine.loader import load_prices

PRICES = [100, 102, 101, 105, 103]
GOLD = Path(__file__).parent.parent / "data" / "gold_daily.csv"


# ---------- moving_average ----------

def test_moving_average_values_and_missing_start():
    result = moving_average(PRICES, 3)
    assert result[:2] == [None, None]
    assert result[2:] == pytest.approx([101.0, 102.666667, 103.0])


def test_moving_average_window_1_is_the_series_itself():
    assert moving_average(PRICES, 1) == PRICES


def test_moving_average_window_longer_than_data_is_all_none():
    assert moving_average(PRICES, 10) == [None] * 5


def test_moving_average_does_not_look_ahead():
    changed = PRICES[:-1] + [999]
    assert moving_average(changed, 3)[:-1] == moving_average(PRICES, 3)[:-1]


# ---------- zscore ----------

def test_zscore_values_and_missing_start():
    result = zscore(PRICES, 3)
    assert result[:2] == [None, None]
    assert result[2:] == pytest.approx([0.0, 1.120897, 0.0])


def test_zscore_uses_n_minus_1():
    # finestra [100, 102, 101]: media 101, scarti -1, +1, 0 -> sd con N-1 = 1.0
    # (con N sarebbe 0.8165): z di 105 sulla finestra [102, 101, 105] vale 1.1209
    assert zscore([100, 102, 101], 3)[2] == pytest.approx(0.0)
    assert zscore([102, 101, 105], 3)[2] == pytest.approx(1.120897, abs=1e-6)


def test_zscore_constant_series_is_none():
    assert zscore([50, 50, 50, 50], 3) == [None, None, None, None]


def test_zscore_does_not_look_ahead():
    changed = PRICES[:-1] + [999]
    assert zscore(changed, 3)[:-1] == zscore(PRICES, 3)[:-1]


@pytest.mark.parametrize("window", [3, 5, 6, 20])
def test_zscore_never_exceeds_the_theoretical_ceiling(window):
    rng = random.Random(1)
    values = [rng.random() * 100 for _ in range(300)]
    ceiling = (window - 1) / math.sqrt(window)
    for z in zscore(values, window):
        if z is not None:
            assert abs(z) <= ceiling + 1e-9


def test_zscore_matches_pandas():
    rng = random.Random(2)
    values = [100 + rng.random() * 10 for _ in range(60)]
    s = pd.Series(values)
    expected = ((s - s.rolling(10).mean()) / s.rolling(10).std()).tolist()
    result = zscore(values, 10)
    for got, want in zip(result, expected):
        if math.isnan(want):
            assert got is None
        else:
            assert got == pytest.approx(want)


# ---------- mean_reversion ----------

def test_mean_reversion_is_flat_while_zscore_is_not_available():
    assert mean_reversion([10, 11, 12], 5, 2.0, 0.5) == [0, 0, 0]


def test_mean_reversion_long_then_exit():
    prices = [10, 10, 10, 10, 10, 7, 8, 10, 10, 10, 10]
    # z: barra 5 = -1.789 (LONG), barre 6-9 = +-0.707 (resta LONG), barra 10 = 0.447 (FLAT)
    assert mean_reversion(prices, 5, 1.5, 0.5) == [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 0]


def test_mean_reversion_short_then_exit():
    prices = [10, 10, 10, 10, 10, 13, 12, 10, 10, 10, 10]
    assert mean_reversion(prices, 5, 1.5, 0.5) == [0, 0, 0, 0, 0, -1, -1, -1, -1, -1, 0]


def test_mean_reversion_entry_wins_over_exit():
    prices = [10, 10, 10, 10, 10, 7, 8, 10, 10, 10, 10]
    # con exit_threshold enorme la condizione di uscita e' sempre vera:
    # alla barra 5 l'ingresso LONG deve comunque vincere
    assert mean_reversion(prices, 5, 1.5, 100)[5] == 1


def test_mean_reversion_only_uses_valid_positions():
    rng = random.Random(3)
    prices = [100 + rng.random() * 20 for _ in range(200)]
    assert set(mean_reversion(prices, 10, 1.5, 0.5)) <= {1, -1, 0}
    assert len(mean_reversion(prices, 10, 1.5, 0.5)) == 200


# ---------- ma_cross ----------

def test_ma_cross_rising_prices_go_long_when_slow_is_available():
    assert ma_cross([1, 2, 3, 4, 5, 6], 2, 3) == [0, 0, 1, 1, 1, 1]


def test_ma_cross_falling_prices_go_short():
    assert ma_cross([6, 5, 4, 3, 2, 1], 2, 3) == [0, 0, -1, -1, -1, -1]


def test_ma_cross_keeps_position_when_averages_are_equal():
    # alla barra 4 le due medie sono uguali (3.0 e 3.0): resta LONG
    assert ma_cross([1, 2, 3, 3, 3, 3], 2, 3) == [0, 0, 1, 1, 1, 1]


def test_ma_cross_constant_prices_stay_flat():
    assert ma_cross([5] * 6, 2, 3) == [0] * 6


def test_ma_cross_switches_from_long_to_short():
    # sale e poi scende: veloce supera la lenta, poi scende sotto
    positions = ma_cross([1, 2, 3, 4, 3, 2, 1], 2, 3)
    assert 1 in positions and positions[-1] == -1


# ---------- risultati verificati sui dati reali (a mano + pandas) ----------

needs_gold = pytest.mark.skipif(not GOLD.exists(), reason="data/gold_daily.csv non presente")


@needs_gold
def test_gold_last_60_mean_reversion_matches_hand_calculation():
    prices = load_prices(GOLD, last_n=60)["close"].tolist()
    pos = mean_reversion(prices, 10, 2.0, 0.5)
    assert (pos.count(1), pos.count(-1), pos.count(0)) == (19, 0, 41)
    # a mano: (4187.1 - 4168.4) + (4030.2 - 4060.4)
    assert total_pnl(prices, pos) == pytest.approx(-11.5)


@needs_gold
def test_gold_last_60_ma_cross_matches_hand_calculation():
    prices = load_prices(GOLD, last_n=60)["close"].tolist()
    pos = ma_cross(prices, 10, 30)
    assert (pos.count(1), pos.count(-1), pos.count(0)) == (0, 31, 29)
    # a mano: SHORT dalla barra 29 alla fine = 4162.3 - 3890.9
    assert total_pnl(prices, pos) == pytest.approx(271.4)


@needs_gold
def test_gold_full_year_results():
    prices = load_prices(GOLD)["close"].tolist()
    mr = mean_reversion(prices, 10, 2.0, 0.5)
    assert (mr.count(1), mr.count(-1), mr.count(0)) == (32, 54, 166)
    assert total_pnl(prices, mr) == pytest.approx(-29.5)
    mc = ma_cross(prices, 10, 30)
    assert (mc.count(1), mc.count(-1), mc.count(0)) == (94, 129, 29)
    assert total_pnl(prices, mc) == pytest.approx(575.4)