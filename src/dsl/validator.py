from src.dsl.ast_nodes import AbsNode, BinaryCondNode, IndicatorNode, StrategyNode
from src.dsl.errors import DSLError


def validate(strategy: StrategyNode) -> list[DSLError]:
    """Controlla il significato di una strategia. Restituisce tutti gli errori trovati."""
    errors: list[DSLError] = []
    _check_has_entry_rule(strategy, errors)
    _check_has_sizing(strategy, errors)
    _check_sizing_value(strategy, errors)
    _check_windows(strategy, errors)
    _check_no_exit_rules(strategy, errors)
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

MIN_WINDOW = {"ma": 1, "zscore": 2}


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

def _check_no_exit_rules(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for rule in strategy.exit_rules:
        errors.append(DSLError("EXIT WHEN non è ancora supportato", line=rule.line))