from src.dsl.ast_nodes import (
    AbsNode, ActionNode, BinaryCondNode, ConstantNode, ExitRuleNode,
    IdentifierNode, IndicatorNode, EntryRuleNode, SizingNode, StrategyNode,
)


def make_mean_reversion():
    z = IndicatorNode("zscore", IdentifierNode("price"), 20)
    short_rule = EntryRuleNode(BinaryCondNode(z, ">", ConstantNode(2.0)), ActionNode("SHORT"))
    long_rule = EntryRuleNode(BinaryCondNode(z, "<", ConstantNode(-2.0)), ActionNode("LONG"))
    exit_rule = ExitRuleNode(BinaryCondNode(AbsNode(z), "<", ConstantNode(0.5)))
    return StrategyNode(
        "MeanReversion",
        entry_rules=[short_rule, long_rule],
        exit_rules=[exit_rule],
        sizing=SizingNode("fixed", 1),
    )


def test_entry_rules_keep_their_order():
    strategy = make_mean_reversion()
    actions = [rule.action.action_type for rule in strategy.entry_rules]
    assert actions == ["SHORT", "LONG"]


def test_one_exit_rule_and_one_sizing():
    strategy = make_mean_reversion()
    assert len(strategy.exit_rules) == 1
    assert strategy.sizing.kind == "fixed"
    assert strategy.sizing.value == 1


def test_exit_rule_applies_abs_to_the_zscore():
    strategy = make_mean_reversion()
    condition = strategy.exit_rules[0].condition
    assert isinstance(condition.left, AbsNode)
    assert condition.left.operand.name == "zscore"
    assert condition.left.operand.window == 20


def test_empty_strategy_has_no_rules_and_no_sizing():
    strategy = StrategyNode("Vuota")
    assert strategy.entry_rules == []
    assert strategy.exit_rules == []
    assert strategy.sizing is None


def test_default_lists_are_not_shared_between_strategies():
    a = StrategyNode("A")
    b = StrategyNode("B")
    a.exit_rules.append(ExitRuleNode(ConstantNode(1)))
    assert b.exit_rules == []