import copy

import pytest

from src.dsl.errors import DSLError
from src.dsl.parser import parse_strategy
from src.dsl.validator import validate


VALID = "STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE fixed(1)\n"

MOVING_AVERAGE_CROSS = """STRATEGY MovingAverageCross
WHEN price.ma(10) > price.ma(30)
THEN LONG
WHEN price.ma(10) < price.ma(30)
THEN SHORT
SIZE percent(2)
"""


def errors_for(source):
    return validate(parse_strategy(source))


# --- 1. Strategie valide -----------------------------------------------------

def test_valid_strategy_has_no_errors():
    assert errors_for(VALID) == []


def test_moving_average_cross_is_valid():
    assert errors_for(MOVING_AVERAGE_CROSS) == []


# --- 2. Almeno una regola d'entrata -----------------------------------------

def test_missing_entry_rule_is_reported():
    errors = errors_for("STRATEGY X\nSIZE fixed(1)\n")
    assert len(errors) == 1
    assert errors[0].line == 1
    assert "regola d'entrata" in errors[0].message


def test_entry_rule_message_names_the_strategy():
    errors = errors_for("STRATEGY Pippo\nSIZE fixed(1)\n")
    assert "Pippo" in errors[0].message


# --- 3. SIZE obbligatorio e controlli  ----------------------------------------------------

def test_missing_size_is_reported():
    errors = errors_for("STRATEGY X\nWHEN price > 1\nTHEN LONG\n")
    assert len(errors) == 1
    assert errors[0].line == 1
    assert "SIZE" in errors[0].message

def test_negative_window_should_be_reported():
    errors = errors_for("STRATEGY X\nWHEN price.ma(-10) > 1\nTHEN LONG\nSIZE fixed(1)\n")
    assert len(errors) == 1


def test_percent_above_one_hundred_should_be_reported():
    errors = errors_for("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE percent(150)\n")
    assert len(errors) == 1

# --- 4. EXIT WHEN non ancora supportato --------------------------------------

EXIT_ONE = "STRATEGY X\nWHEN price > 1\nTHEN LONG\nEXIT WHEN price < 0\nSIZE fixed(1)\n"
EXIT_TWO = "STRATEGY X\nWHEN price > 1\nTHEN LONG\nEXIT WHEN price < 0\nEXIT WHEN volume > 5\nSIZE fixed(1)\n"


def test_exit_rule_is_reported_on_its_own_line():
    errors = errors_for(EXIT_ONE)
    assert len(errors) == 1
    assert errors[0].line == 4
    assert "EXIT WHEN" in errors[0].message


def test_each_exit_rule_gets_its_own_error():
    errors = errors_for(EXIT_TWO)
    assert [error.line for error in errors] == [4, 5]


# --- 5. Più errori insieme ---------------------------------------------------

def test_all_errors_are_collected_not_just_the_first():
    errors = errors_for("STRATEGY X\nEXIT WHEN price > 1\n")
    assert [error.line for error in errors] == [1, 1, 2]
    messages = " | ".join(error.message for error in errors)
    assert "regola d'entrata" in messages
    assert "SIZE" in messages
    assert "EXIT WHEN" in messages


def test_errors_are_dsl_errors_with_the_line_in_the_text():
    errors = errors_for("STRATEGY X\nSIZE fixed(1)\n")
    assert all(isinstance(error, DSLError) for error in errors)
    assert str(errors[0]).startswith("riga 1:")


def test_validate_does_not_modify_the_strategy():
    strategy = parse_strategy(EXIT_TWO)
    before = copy.deepcopy(strategy)
    validate(strategy)
    assert strategy == before

# --- 6. Finestre degli indicatori ---------------------------------------------

def program(entry="price > 1", size="fixed(1)"):
    return f"STRATEGY X\nWHEN {entry}\nTHEN LONG\nSIZE {size}\n"


@pytest.mark.parametrize("expression", [
    "price.ma(1) > 1", "price.ma(10) > 1", "price.zscore(2) > 1", "price.zscore(20) > 1",
])
def test_valid_windows_are_accepted(expression):
    assert errors_for(program(expression)) == []


@pytest.mark.parametrize("expression", [
    "price.ma(0) > 1", "price.ma(-10) > 1",
    "price.zscore(1) > 1", "price.zscore(0) > 1", "price.zscore(-5) > 1",
])
def test_invalid_windows_are_reported_with_line_and_reason(expression):
    errors = errors_for(program(expression))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "finestra" in errors[0].message


def test_window_is_checked_on_the_right_side_too():
    errors = errors_for(program("price > price.ma(0)"))
    assert len(errors) == 1 and "finestra" in errors[0].message


def test_window_is_checked_inside_abs_and_exit_rules():
    source = program() + "EXIT WHEN abs(price.zscore(1)) < 0.5\n"
    messages = [error.message for error in errors_for(source)]
    assert any("finestra" in message for message in messages)


# --- 7. Dimensione della posizione --------------------------------------------

@pytest.mark.parametrize("size", [
    "fixed(1)", "fixed(100)", "fixed(2.0)",
    "percent(2)", "percent(0.02)", "percent(33.33)", "percent(100)",
])
def test_valid_sizes_are_accepted(size):
    assert errors_for(program(size=size)) == []


@pytest.mark.parametrize("size", ["fixed(0)", "fixed(-1)", "fixed(1.5)"])
def test_invalid_fixed_is_reported(size):
    errors = errors_for(program(size=size))
    assert len(errors) == 1
    assert errors[0].line == 4
    assert "fixed" in errors[0].message


@pytest.mark.parametrize("size", ["percent(0)", "percent(-5)", "percent(100.01)", "percent(150)"])
def test_percent_out_of_range_is_reported(size):
    errors = errors_for(program(size=size))
    assert len(errors) == 1
    assert errors[0].line == 4
    assert "percent" in errors[0].message


def test_percent_with_more_than_two_decimals_is_reported():
    errors = errors_for(program(size="percent(2.555)"))
    assert len(errors) == 1
    assert "decimali" in errors[0].message