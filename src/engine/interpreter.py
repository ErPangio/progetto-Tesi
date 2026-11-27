"""Interprete: percorre l'AST di una strategia e produce le posizioni barra per barra.

Posizioni: 1 = LONG, -1 = SHORT, 0 = FLAT (come nelle baseline).
Entrata e uscita avvengono alla chiusura della barra in cui la condizione è vera.
"""
from dataclasses import dataclass, field

from src.dsl.ast_nodes import (
    AbsNode, BinaryCondNode, ConstantNode, IdentifierNode, IndicatorNode, StrategyNode,
)
from src.dsl.errors import DSLError
from engine import indicators

LONG, SHORT, FLAT = 1, -1, 0


@dataclass
class RunResult:
    positions: list[int]
    conflicts: list[int] = field(default_factory=list)  # indici delle barre in conflitto


# --- 1. Valori: da un nodo-espressione a una serie (una lista con un valore per barra) ---

def _column(df, name):
    """Colonna del dataset come lista; i valori vuoti diventano None."""
    if name not in df.columns:
        raise DSLError(f"il dataset non ha la colonna '{name}', richiesta dalla strategia")
    return [None if v != v else v for v in df[name].tolist()]   # v != v è vero solo per NaN


def evaluate(node, df) -> list:
    """Serie dei valori di un'espressione, una per barra; None dove non è definita."""
    n = len(df)
    if isinstance(node, ConstantNode):
        return [node.value] * n
    if isinstance(node, IdentifierNode):
        if node.name == "price":
            return _column(df, "close")
        if node.name == "volume":
            return _column(df, "volume")
        if node.name == "return":
            return indicators.simple_return(_column(df, "close"))
        raise DSLError(f"feature '{node.name}' non valutabile qui", line=node.line)
    if isinstance(node, IndicatorNode):
        values = evaluate(node.source, df)
        return getattr(indicators, node.name)(values, node.window)
    if isinstance(node, AbsNode):
        return [None if v is None else abs(v) for v in evaluate(node.operand, df)]
    raise DSLError(f"nodo {type(node).__name__} non valutabile", line=node.line)

# --- 2. Condizioni: da un confronto a una serie di vero/falso ---

_COMPARE = {
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "==": lambda a, b: a == b,
}
_FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "=="}


def _is_hl(node):
    return isinstance(node, IdentifierNode) and node.name == "hl"


def condition_series(cond: BinaryCondNode, df) -> list[bool]:
    """Vero/falso a ogni barra. Se un lato non è definito la condizione è falsa."""
    left, op, right = cond.left, cond.op, cond.right
    if _is_hl(right):                      # e < hl  equivale a  hl > e
        left, op, right = right, _FLIP[op], left
    if _is_hl(left):
        if op == "==":                     # il validatore lo rifiuta: difesa in più
            raise DSLError("hl non si può confrontare con ==", line=cond.line)
        # hl < e vale low < e; hl > e vale high > e
        left_values = _column(df, "low" if op in ("<", "<=") else "high")
    else:
        left_values = evaluate(left, df)
    right_values = evaluate(right, df)
    compare = _COMPARE[op]
    return [
        a is not None and b is not None and compare(a, b)
        for a, b in zip(left_values, right_values)
    ]

# --- 3. Macchina a stati: dalle condizioni alle posizioni ---

def run(strategy: StrategyNode, df) -> RunResult:
    n = len(df)
    long_hits = [False] * n
    short_hits = [False] * n
    for rule in strategy.entry_rules:
        hits = condition_series(rule.condition, df)
        target = long_hits if rule.action.action_type == "LONG" else short_hits
        target[:] = [a or b for a, b in zip(target, hits)]
    exit_hits = [False] * n
    for rule in strategy.exit_rules:
        hits = condition_series(rule.condition, df)
        exit_hits = [a or b for a, b in zip(exit_hits, hits)]

    positions, conflicts, position = [], [], FLAT
    for t in range(n):
        if long_hits[t] and short_hits[t]:       # conflitto: FLAT e avviso
            position = FLAT
            conflicts.append(t)
        elif long_hits[t]:
            position = LONG
        elif short_hits[t]:
            position = SHORT
        elif position != FLAT and exit_hits[t]:  # l'entrata vince sull'uscita
            position = FLAT
        positions.append(position)
    return RunResult(positions, conflicts)