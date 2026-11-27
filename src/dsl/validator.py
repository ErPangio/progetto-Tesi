from src.dsl.ast_nodes import AbsNode, BinaryCondNode, IdentifierNode, IndicatorNode, StrategyNode
from src.dsl.errors import DSLError

MIN_WINDOW = {"ma": 1, "zscore": 2, "volatility": 2}

def validate(strategy: StrategyNode) -> list[DSLError]:
    """Controlla il significato di una strategia. Restituisce tutti gli errori trovati."""
    errors: list[DSLError] = []
    _check_has_entry_rule(strategy, errors)
    _check_has_sizing(strategy, errors)
    _check_sizing_value(strategy, errors)
    _check_windows(strategy, errors)
    _check_hl_comparator(strategy, errors)
    _check_hl_in_abs(strategy, errors)
    _check_hl_as_indicator_source(strategy, errors)
    _check_hl_both_sides(strategy, errors)
    _check_volatility_source(strategy, errors)
    return errors


def _check_has_entry_rule(strategy: StrategyNode, errors: list[DSLError]) -> None:
    if not strategy.entry_rules:
        errors.append(DSLError(
            f"la strategia {strategy.name} non ha nessuna regola d'entrata "
            "(serve almeno un WHEN ... THEN)",
            line=strategy.line,
        ))


def _check_has_sizing(strategy: StrategyNode, errors: list[DSLError]) -> None:
    if strategy.sizing is None:
        errors.append(DSLError(
            "manca la dimensione della posizione (aggiungi per esempio SIZE fixed(1))",
            line=strategy.line,
        ))

def _check_sizing_value(strategy: StrategyNode, errors: list[DSLError]) -> None:
    sizing = strategy.sizing
    if sizing is None:
        return
    value = sizing.value
    if sizing.kind == "fixed":
        if value <= 0 or not value.is_integer():
            errors.append(DSLError(
                f"SIZE fixed deve essere un intero positivo (trovato {value:g})",
                line=sizing.line,
            ))
    elif sizing.kind == "percent":
        if not 0 < value <= 100:
            errors.append(DSLError(
                f"SIZE percent deve essere maggiore di 0 e al massimo 100 (trovato {value:g})",
                line=sizing.line,
            ))
        elif round(value, 2) != value:
            errors.append(DSLError(
                f"SIZE percent ammette al massimo 2 cifre decimali (trovato {value:g})",
                line=sizing.line,
            ))



def _indicators(node):
    """Tutti gli IndicatorNode dentro un'espressione o una condizione."""
    if isinstance(node, IndicatorNode):
        yield node
    elif isinstance(node, BinaryCondNode):
        yield from _indicators(node.left)
        yield from _indicators(node.right)
    elif isinstance(node, AbsNode):
        yield from _indicators(node.operand)


def _check_windows(strategy: StrategyNode, errors: list[DSLError]) -> None:
    conditions = [rule.condition for rule in strategy.entry_rules]
    conditions += [rule.condition for rule in strategy.exit_rules]
    for condition in conditions:
        for indicator in _indicators(condition):
            minimum = MIN_WINDOW[indicator.name]
            if indicator.window < minimum:
                errors.append(DSLError(
                    f"{indicator.source.name}.{indicator.name}({indicator.window}): "
                    f"la finestra deve essere almeno {minimum}",
                    line=indicator.line,
                ))


def _is_hl(node) -> bool:
    return isinstance(node, IdentifierNode) and node.name == "hl"


def _conditions(strategy: StrategyNode):
    for rule in [*strategy.entry_rules, *strategy.exit_rules]:
        yield rule.condition


def _check_hl_comparator(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for condition in _conditions(strategy):
        if condition.op == "==" and (_is_hl(condition.left) or _is_hl(condition.right)):
            errors.append(DSLError(
                "hl non si può confrontare con ==: usa <, <=, > oppure >=",
                line=condition.line,
            ))

def _nodes(node):
    """Tutti i nodi dentro un'espressione o una condizione, compreso il nodo stesso."""
    yield node
    if isinstance(node, BinaryCondNode):
        yield from _nodes(node.left)
        yield from _nodes(node.right)
    elif isinstance(node, AbsNode):
        yield from _nodes(node.operand)
    elif isinstance(node, IndicatorNode):
        yield from _nodes(node.source)


def _check_hl_both_sides(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for condition in _conditions(strategy):
        if _is_hl(condition.left) and _is_hl(condition.right):
            errors.append(DSLError(
                "hl non può stare su entrambi i lati dello stesso confronto",
                line=condition.line,
            ))


def _check_hl_in_abs(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for condition in _conditions(strategy):
        for node in _nodes(condition):
            if isinstance(node, AbsNode) and _is_hl(node.operand):
                errors.append(DSLError(
                    "abs(hl) non è ammesso: hl ha due valori (high e low), non uno solo",
                    line=node.line,
                ))


def _check_hl_as_indicator_source(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for condition in _conditions(strategy):
        for node in _nodes(condition):
            if isinstance(node, IndicatorNode) and _is_hl(node.source):
                errors.append(DSLError(
                    f"hl.{node.name}({node.window}): hl non può essere la sorgente di un indicatore",
                    line=node.line,
                ))

def _check_volatility_source(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for condition in _conditions(strategy):
        for node in _nodes(condition):
            if isinstance(node, IndicatorNode) and node.name == "volatility" and node.source.name != "price":
                errors.append(DSLError(
                    f"{node.source.name}.volatility({node.window}): la volatilità si calcola solo su price",
                    line=node.line,
                ))

