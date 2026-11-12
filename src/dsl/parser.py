from pathlib import Path

from lark import Lark
from lark.exceptions import VisitError

from src.dsl.errors import DSLError
from src.dsl.transformer import ToAST

_GRAMMAR = Path(__file__).with_name("strategy.lark").read_text(encoding="utf-8")

parser = Lark(_GRAMMAR, start="start", parser="lalr", propagate_positions=True)


def parse_strategy(text):
    """Testo della strategia -> StrategyNode."""
    tree = parser.parse(text)
    try:
        return ToAST().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, DSLError):
            raise error.orig_exc from None
        raise