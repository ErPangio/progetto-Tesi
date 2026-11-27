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

# --- 4. EXIT WHEN ---------------------------------------------------------------

EXIT_ONE = "STRATEGY X\nWHEN price > 1\nTHEN LONG\nEXIT WHEN price < 0\nSIZE fixed(1)\n"
EXIT_TWO = "STRATEGY X\nWHEN price > 1\nTHEN LONG\nEXIT WHEN price < 0\nEXIT WHEN volume > 5\nSIZE fixed(1)\n"


def test_one_exit_rule_is_accepted():
    assert errors_for(EXIT_ONE) == []


def test_several_exit_rules_are_accepted():
    assert errors_for(EXIT_TWO) == []


def test_exit_rule_does_not_replace_the_entry_rule():
    errors = errors_for("STRATEGY X\nEXIT WHEN price < 0\nSIZE fixed(1)\n")
    assert len(errors) == 1
    assert "regola d'entrata" in errors[0].message

# --- 5. Più errori insieme ---------------------------------------------------

def test_all_errors_are_collected_not_just_the_first():
    errors = errors_for("STRATEGY X\nEXIT WHEN price > 1\n")
    assert [error.line for error in errors] == [1, 1]
    messages = " | ".join(error.message for error in errors)
    assert "regola d'entrata" in messages
    assert "SIZE" in messages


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

# --- 8. hl non ammessi--------------------------------------------

@pytest.mark.parametrize("expression", [
    "hl < 100", "hl <= 100", "hl > 100", "hl >= 100", "100 < hl", "hl > price.ma(10)",
])
def test_hl_with_ordering_comparators_is_accepted(expression):
    assert errors_for(program(expression)) == []


@pytest.mark.parametrize("expression", ["hl == 100", "100 == hl", "hl == price"])
def test_hl_with_equality_is_reported_with_line_and_reason(expression):
    errors = errors_for(program(expression))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "hl" in errors[0].message and "==" in errors[0].message


def test_hl_equality_is_checked_in_exit_rules():
    source = program() + "EXIT WHEN hl == 100\n"
    messages = [error.message for error in errors_for(source)]
    assert any("hl non si può confrontare con ==" in message for message in messages)


def test_equality_is_still_accepted_for_other_features():
    assert errors_for(program("price == 100")) == []


def test_hl_on_both_sides_is_reported():
    errors = errors_for(program("hl > hl"))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "entrambi i lati" in errors[0].message


@pytest.mark.parametrize("expression", ["abs(hl) > 1", "abs(abs(hl)) > 1", "1 < abs(hl)"])
def test_hl_inside_abs_is_reported(expression):
    errors = errors_for(program(expression))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "abs(hl)" in errors[0].message


@pytest.mark.parametrize("expression", ["hl.ma(5) > 1", "1 < hl.zscore(10)"])
def test_hl_as_indicator_source_is_reported(expression):
    errors = errors_for(program(expression))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "sorgente di un indicatore" in errors[0].message


def test_hl_misuse_is_checked_in_exit_rules():
    source = program() + "EXIT WHEN abs(hl) < 1\n"
    messages = [error.message for error in errors_for(source)]
    assert any("abs(hl)" in message for message in messages)


@pytest.mark.parametrize("expression", ["abs(price) > 1", "price.ma(5) > hl", "hl < price.ma(5)"])
def test_other_uses_around_hl_are_still_accepted(expression):
    assert errors_for(program(expression)) == []


# --- 10. volatility: finestra e sorgente ------------------------------------------


@pytest.mark.parametrize("expression", ["price.volatility(2) > 0.01", "price.volatility(20) > 0.01"])
def test_valid_volatility_is_accepted(expression):
    assert errors_for(program(expression)) == []


@pytest.mark.parametrize("expression", [
    "price.volatility(1) > 0.01", "price.volatility(0) > 0.01", "price.volatility(-5) > 0.01",
])
def test_volatility_window_must_be_at_least_two(expression):
    errors = errors_for(program(expression))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "finestra" in errors[0].message


@pytest.mark.parametrize("expression", ["volume.volatility(10) > 1", "return.volatility(10) > 1"])
def test_volatility_only_on_price(expression):
    errors = errors_for(program(expression))
    assert len(errors) == 1
    assert errors[0].line == 2
    assert "solo su price" in errors[0].message


def test_volatility_is_checked_in_exit_rules():
    source = program() + "EXIT WHEN volume.volatility(10) < 1\n"
    messages = [error.message for error in errors_for(source)]
    assert any("solo su price" in message for message in messages)