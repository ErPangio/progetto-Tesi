from src.dsl.ast_nodes import StrategyNode
from src.dsl.errors import DSLError


def validate(strategy: StrategyNode) -> list[DSLError]:
    """Controlla il significato di una strategia. Restituisce tutti gli errori trovati."""
    errors: list[DSLError] = []
    _check_has_entry_rule(strategy, errors)
    _check_has_sizing(strategy, errors)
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


def _check_no_exit_rules(strategy: StrategyNode, errors: list[DSLError]) -> None:
    for rule in strategy.exit_rules:
        errors.append(DSLError("EXIT WHEN non è ancora supportato", line=rule.line))