import pytest

from engine.baselines import (
    always_long,
    always_short,
    coin_flip,
    pnl_per_interval,
    random_series,
    total_pnl,
)

PRICES = [100, 102, 101, 105, 103]


def test_always_long_positions():
    assert always_long(PRICES) == [1, 1, 1, 1, 1]


def test_always_short_positions():
    assert always_short(PRICES) == [-1, -1, -1, -1, -1]


def test_always_long_pnl_per_interval():
    assert pnl_per_interval(PRICES, always_long(PRICES)) == [2, -1, 4, -2]


def test_always_short_pnl_per_interval():
    assert pnl_per_interval(PRICES, always_short(PRICES)) == [-2, 1, -4, 2]


def test_always_long_total_pnl_is_last_minus_first_price():
    assert total_pnl(PRICES, always_long(PRICES)) == 3


def test_always_short_total_pnl_is_opposite_of_long():
    assert total_pnl(PRICES, always_short(PRICES)) == -3


def test_size_scales_pnl():
    assert total_pnl(PRICES, always_long(PRICES), size=2) == 6


def test_constant_prices_give_zero_pnl():
    assert total_pnl([50, 50, 50], always_long([50, 50, 50])) == 0


def test_length_mismatch_is_rejected():
    with pytest.raises(ValueError):
        pnl_per_interval(PRICES, [1, 1])


def test_coin_flip_is_reproducible_with_the_same_seed():
    assert coin_flip(PRICES * 20, seed=7) == coin_flip(PRICES * 20, seed=7)


def test_coin_flip_changes_with_the_seed():
    assert coin_flip(PRICES * 20, seed=1) != coin_flip(PRICES * 20, seed=2)


def test_coin_flip_only_uses_long_and_short():
    assert set(coin_flip(PRICES * 20, seed=3)) <= {1, -1}


def test_coin_flip_has_one_position_per_price():
    assert len(coin_flip(PRICES, seed=3)) == len(PRICES)


def test_coin_flip_follows_the_random_numbers():
    numbers = random_series(len(PRICES), seed=5)
    expected = [1 if u > 0.5 else -1 for u in numbers]
    assert coin_flip(PRICES, seed=5) == expected