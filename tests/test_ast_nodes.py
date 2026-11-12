import pytest
from src.dsl.ast_nodes import (ConstantNode, EntryRuleNode, ActionNode, IdentifierNode, BinaryCondNode, ExitRuleNode, SizingNode, StrategyNode,)

def test_line_is_optional():
    assert ConstantNode(2.0).line is None


def test_line_can_be_set_by_name():
    assert ConstantNode(2.0, line=4).line == 4

def test_line_can_be_set_by_name_2():
    node = ConstantNode(2.0, line=4)
    assert node.value == 2.0
    assert node.line == 4

def test_line_cannot_be_positional():
    with pytest.raises(TypeError):
        ConstantNode(4, 2.0)

def test_sizing_node_stores_kind_value_and_line():
    s = SizingNode("percent", 0.02, line=3)
    assert s.kind == "percent"
    assert s.value == 0.02
    assert s.line == 3


def test_exit_rule_holds_its_condition():
    cond = BinaryCondNode(IdentifierNode("close"), "<", ConstantNode(0.5))
    rule = ExitRuleNode(cond, line = 5)
    assert rule.condition is cond
    assert rule.line == 5


def test_exit_rule_requires_a_condition():
    with pytest.raises(TypeError):
        ExitRuleNode()

def test_strategy_node_can_hold_rules_and_sizing():
    entry_rule = EntryRuleNode(
        condition=BinaryCondNode(IdentifierNode("close"), ">", ConstantNode(1.0)),
        action=ActionNode("BUY"),
        line=8
    )
    exit_rule = ExitRuleNode(BinaryCondNode(IdentifierNode("close"), "<", ConstantNode(0.5)))
    sizing = SizingNode("fixed", 100)
    strategy = StrategyNode(name="MyStrategy", entry_rules=[entry_rule], exit_rules=[exit_rule], sizing=sizing, line=10)

    assert strategy.name == "MyStrategy"
    assert strategy.entry_rules == [entry_rule]
    assert strategy.exit_rules == [exit_rule]
    assert strategy.sizing == sizing
    assert strategy.line == 10      