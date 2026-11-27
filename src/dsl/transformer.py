from lark import Transformer, v_args

from src.dsl.ast_nodes import (
    AbsNode, ActionNode, BinaryCondNode, ConstantNode, EntryRuleNode,
    ExitRuleNode, IdentifierNode, IndicatorNode, SizingNode, StrategyNode,
)
from src.dsl.errors import DSLError


@v_args(meta=True)
class ToAST(Transformer):
    """Converte il parse tree di Lark nell'AST di ast_nodes.py."""

    # --- foglie -------------------------------------------------------------
    def feature(self, meta, children):
        return IdentifierNode(str(children[0]), line=meta.line)

    def feature_expr(self, meta, children):
        return children[0]          # è già un IdentifierNode

    def number(self, meta, children):
        return ConstantNode(float(children[0]), line=meta.line)

    def action(self, meta, children):
        return ActionNode(str(children[0]), line=meta.line)

    # --- espressioni --------------------------------------------------------
    def ma(self, meta, children):
        source, window = children
        return IndicatorNode("ma", source, int(window), line=meta.line)

    def zscore(self, meta, children):
        source, window = children
        return IndicatorNode("zscore", source, int(window), line=meta.line)

    def volatility(self, meta, children):
        source, window = children
        return IndicatorNode("volatility", source, int(window), line=meta.line)

    def abs_expr(self, meta, children):
        return AbsNode(children[0], line=meta.line)

    def condition(self, meta, children):
        left, op, right = children
        return BinaryCondNode(left, str(op), right, line=meta.line)

    # --- sizing -------------------------------------------------------------
    def fixed(self, meta, children):
        return SizingNode("fixed", float(children[0]), line=meta.line)

    def percent(self, meta, children):
        return SizingNode("percent", float(children[0]), line=meta.line)

    def size_rule(self, meta, children):
        return children[0]          # è già un SizingNode

    # --- regole e strategia -------------------------------------------------
    def entry_rule(self, meta, children):
        condition, action = children
        return EntryRuleNode(condition, action, line=meta.line)

    def exit_rule(self, meta, children):
        return ExitRuleNode(children[0], line=meta.line)

    def start(self, meta, children):
        name, *rules = children
        strategy = StrategyNode(str(name), line=meta.line)
        for rule in rules:
            if isinstance(rule, EntryRuleNode):
                strategy.entry_rules.append(rule)
            elif isinstance(rule, ExitRuleNode):
                strategy.exit_rules.append(rule)
            elif strategy.sizing is None:
                strategy.sizing = rule
            else:
                raise DSLError(
                    f"SIZE dichiarato più di una volta (la prima è a riga {strategy.sizing.line})",
                    line=rule.line,
                )
        return strategy