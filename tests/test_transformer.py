import pytest
from lark import UnexpectedInput

from src.dsl.ast_nodes import (
    AbsNode, BinaryCondNode, ConstantNode, EntryRuleNode, ExitRuleNode,
    IdentifierNode, IndicatorNode, SizingNode, StrategyNode,
)
from src.dsl.errors import DSLError
from src.dsl.parser import parse_strategy


# Nota: i nodi si confrontano anche sul campo `line`, quindi qui controlliamo
# i campi uno per uno invece di confrontare interi oggetti.

MOVING_AVERAGE_CROSS = """STRATEGY MovingAverageCross
WHEN price.ma(10) > price.ma(30)
THEN LONG
WHEN price.ma(10) < price.ma(30)
THEN SHORT
SIZE percent(2)
"""

MEAN_REVERSION = """STRATEGY MeanReversion
WHEN price.zscore(20) > 2.0
THEN SHORT
WHEN price.zscore(20) < -2.0
THEN LONG
EXIT WHEN abs(price.zscore(20)) < 0.5
SIZE fixed(1)
"""


# --- 1. Forma della strategia ------------------------------------------------

def test_returns_a_strategy_node_with_its_name():
    strategy = parse_strategy(MOVING_AVERAGE_CROSS)
    assert isinstance(strategy, StrategyNode)
    assert strategy.name == "MovingAverageCross"


def test_moving_average_cross_has_two_entries_and_no_exit():
    strategy = parse_strategy(MOVING_AVERAGE_CROSS)
    assert len(strategy.entry_rules) == 2
    assert strategy.exit_rules == []
    assert all(isinstance(rule, EntryRuleNode) for rule in strategy.entry_rules)


def test_entry_rules_keep_the_order_of_the_file():
    strategy = parse_strategy(MEAN_REVERSION)
    actions = [rule.action.action_type for rule in strategy.entry_rules]
    assert actions == ["SHORT", "LONG"]


def test_first_rule_of_moving_average_cross_in_detail():
    rule = parse_strategy(MOVING_AVERAGE_CROSS).entry_rules[0]
    condition = rule.condition
    assert isinstance(condition, BinaryCondNode)
    assert condition.op == ">"
    assert isinstance(condition.left, IndicatorNode)
    assert condition.left.name == "ma"
    assert condition.left.window == 10
    assert isinstance(condition.right, IndicatorNode)
    assert condition.right.window == 30
    assert rule.action.action_type == "LONG"


def test_indicator_source_is_an_identifier_node():
    rule = parse_strategy(MOVING_AVERAGE_CROSS).entry_rules[0]
    source = rule.condition.left.source
    assert isinstance(source, IdentifierNode)
    assert source.name == "price"


# --- 2. Tipi dei valori ------------------------------------------------------

def test_window_is_an_int():
    rule = parse_strategy(MOVING_AVERAGE_CROSS).entry_rules[0]
    assert type(rule.condition.left.window) is int


def test_numbers_in_conditions_are_floats():
    rule = parse_strategy("STRATEGY X\nWHEN price > 1\nTHEN LONG").entry_rules[0]
    assert type(rule.condition.right.value) is float
    assert rule.condition.right.value == 1.0


def test_negative_numbers_are_kept():
    strategy = parse_strategy(MEAN_REVERSION)
    threshold = strategy.entry_rules[1].condition.right
    assert isinstance(threshold, ConstantNode)
    assert threshold.value == -2.0


def test_fixed_sizing_is_an_float():
    strategy = parse_strategy("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE fixed(3)")
    assert strategy.sizing.kind == "fixed"
    assert strategy.sizing.value == 3
    assert type(strategy.sizing.value) is float

def test_fixed_sizing_accepts_decimals():
    strategy = parse_strategy("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE fixed(1.5)")
    assert strategy.sizing.value == 1.5


def test_percent_sizing_is_a_float():
    strategy = parse_strategy(MOVING_AVERAGE_CROSS)
    assert strategy.sizing.kind == "percent"
    assert strategy.sizing.value == 2


# --- 3. Operatori e feature --------------------------------------------------

@pytest.mark.parametrize("comparator", [">", "<", ">=", "<=", "=="])
def test_comparator_is_preserved(comparator):
    source = f"STRATEGY X\nWHEN price {comparator} 1\nTHEN LONG"
    rule = parse_strategy(source).entry_rules[0]
    assert rule.condition.op == comparator


@pytest.mark.parametrize("feature", ["price", "volume", "return", "hl"])
def test_feature_becomes_an_identifier_node(feature):
    source = f"STRATEGY X\nWHEN {feature} > 1\nTHEN LONG"
    left = parse_strategy(source).entry_rules[0].condition.left
    assert isinstance(left, IdentifierNode)
    assert left.name == feature


def test_abs_wraps_the_indicator_in_the_exit_rule():
    # L'uscita viene costruita; sarà il validatore a dire che non è ancora supportata.
    strategy = parse_strategy(MEAN_REVERSION)
    assert len(strategy.exit_rules) == 1
    exit_rule = strategy.exit_rules[0]
    assert isinstance(exit_rule, ExitRuleNode)
    left = exit_rule.condition.left
    assert isinstance(left, AbsNode)
    assert left.operand.name == "zscore"
    assert left.operand.window == 20

def test_volatility_becomes_an_indicator_node():
    source = "STRATEGY X\nWHEN price.volatility(20) > 0.02\nTHEN LONG"
    left = parse_strategy(source).entry_rules[0].condition.left
    assert isinstance(left, IndicatorNode)
    assert left.name == "volatility"
    assert left.source.name == "price"
    assert left.window == 20


# --- 4. Righe ----------------------------------------------------------------

def test_every_node_keeps_its_line():
    strategy = parse_strategy(MOVING_AVERAGE_CROSS)
    assert strategy.line == 1
    assert [rule.line for rule in strategy.entry_rules] == [2, 4]
    assert [rule.action.line for rule in strategy.entry_rules] == [3, 5]
    assert strategy.sizing.line == 6


def test_line_of_nested_nodes():
    rule = parse_strategy(MOVING_AVERAGE_CROSS).entry_rules[0]
    assert rule.condition.line == 2
    assert rule.condition.left.line == 2
    assert rule.condition.left.source.line == 2


# --- 5. SIZE -----------------------------------------------------------------

def test_missing_size_leaves_sizing_empty():
    strategy = parse_strategy("STRATEGY X\nWHEN price > 1\nTHEN LONG")
    assert strategy.sizing is None


def test_size_can_come_before_the_rules():
    strategy = parse_strategy("STRATEGY X\nSIZE fixed(2)\nWHEN price > 1\nTHEN LONG")
    assert strategy.sizing.value == 2
    assert len(strategy.entry_rules) == 1


def test_two_sizes_raise_a_dsl_error_on_the_second_line():
    source = "STRATEGY X\nSIZE fixed(1)\nWHEN price > 1\nTHEN LONG\nSIZE fixed(2)\n"
    with pytest.raises(DSLError) as error:
        parse_strategy(source)
    assert error.value.line == 5
    assert "riga 2" in error.value.message
    assert str(error.value).startswith("riga 5:")


# --- 6. Cosa spetta ad altri -------------------------------------------------

def test_syntax_errors_still_come_from_lark():
    with pytest.raises(UnexpectedInput):
        parse_strategy("STRATEGY X\nWHEN price > 1 LONG")


def test_strategy_without_entry_rules_is_built_anyway():
    # Il transformer non giudica: "almeno una regola d'entrata" è del validatore.
    strategy = parse_strategy("STRATEGY X\nSIZE fixed(1)")
    assert strategy.entry_rules == []


# --- 7. DSLError -------------------------------------------------------------

def test_dsl_error_message_includes_the_line():
    assert str(DSLError("qualcosa non va", line=3)) == "riga 3: qualcosa non va"


def test_dsl_error_without_line_is_just_the_message():
    assert str(DSLError("qualcosa non va")) == "qualcosa non va"