import pytest
from lark import UnexpectedInput

from src.dsl.parser import parser, parse_strategy
from src.dsl.validator import validate


MEAN_REVERSION = """STRATEGY MeanReversion
WHEN price.zscore(20) > 2.0
THEN SHORT
WHEN price.zscore(20) < -2.0
THEN LONG
EXIT WHEN abs(price.zscore(20)) < 0.5
SIZE fixed(1)
"""

MOVING_AVERAGE_CROSS = """STRATEGY MovingAverageCross
WHEN price.ma(10) > price.ma(30)
THEN LONG
WHEN price.ma(10) < price.ma(30)
THEN SHORT
SIZE percent(2)
"""


# --- 1. Programmi validi -----------------------------------------------------

@pytest.mark.parametrize(
    "source",
    [
        pytest.param(MEAN_REVERSION, id="mean_reversion"),
        pytest.param(MOVING_AVERAGE_CROSS, id="moving_average_cross"),
    ],
)
def test_document_examples_parse(source):
    # Se il parser solleva un'eccezione, il test fallisce da solo.
    parser.parse(source)


@pytest.mark.parametrize("comparator", [">", "<", ">=", "<=", "=="])
def test_every_comparator_is_accepted(comparator):
    parser.parse(f"STRATEGY X\nWHEN price {comparator} 1\nTHEN LONG")


def test_program_can_be_written_on_a_single_line():
    # Gli spazi e gli a capo non contano.
    parser.parse("STRATEGY X WHEN price > 1 THEN LONG")


def test_size_can_appear_anywhere():
    # Decisione: SIZE è libero nella posizione, non solo in fondo.
    parser.parse("STRATEGY X\nSIZE fixed(1)\nWHEN price > 1\nTHEN LONG")


def test_several_exit_rules_are_accepted():
    parser.parse(
        "STRATEGY X\nWHEN price > 1\nTHEN LONG\n"
        "EXIT WHEN price < 0\nEXIT WHEN volume > 100"
    )


def test_parser_accepts_two_size_declarations():
    # Il doppio SIZE non è un errore di sintassi: lo fermerà il transformer.
    parser.parse("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE fixed(1)\nSIZE fixed(2)")


# --- 2. Validi per il parser, da rifiutare più avanti (validatore) ----------

@pytest.mark.parametrize(
    "source",
    [
        pytest.param("STRATEGY X\nWHEN price.ma(-10) > 1\nTHEN LONG", id="negative_window"),
        pytest.param("STRATEGY X\nWHEN price.ma(0) > 1\nTHEN LONG", id="zero_window"),
        pytest.param("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE percent(250)", id="percent_above_hundred"),
        pytest.param("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE fixed(-1)", id="negative_fixed_size"),
    ],
)
def test_semantic_errors_are_not_syntax_errors(source):
    parser.parse(source)


# --- 3. Errori sintattici, con la riga giusta --------------------------------

SYNTAX_ERRORS = [
    pytest.param("STRATEGY X\nWHEN price > 1 LONG", 2, id="missing_then"),
    pytest.param("STRATEGY X\nWHEN price.ma(10 > 1\nTHEN LONG", 2, id="unclosed_parenthesis"),
    pytest.param("STRATEGY X\nWHEN price > 1\nTHEN BUY", 3, id="unknown_action"),
    pytest.param("STRATEGY X\nWHEN price > 1\nTHEN FLAT", 3, id="flat_is_not_an_action"),
    pytest.param("STRATEGY X\nWHEN price > 1\nTHEN CLOSE", 3, id="close_is_not_an_action"),
    pytest.param("STRATEGY X\nWHEN foo > 5\nTHEN LONG", 2, id="unknown_feature"),
    pytest.param("STRATEGY X\nWHEN volumee > 5\nTHEN LONG", 2, id="typo_in_feature"),
    pytest.param("STRATEGY X\nWHEN price = 1\nTHEN LONG", 2, id="invalid_comparator"),
    pytest.param("STRATEGY X\nWHEN price.rsi(14) > 1\nTHEN LONG", 2, id="unknown_indicator"),
    pytest.param("STRATEGY X\nWHEN price > 1\nTHEN LONG\nSIZE half(1)", 4, id="unknown_sizing"),
    pytest.param("WHEN price > 1\nTHEN LONG", 1, id="missing_strategy_keyword"),
    pytest.param("STRATEGY X\nwhen price > 1\nTHEN LONG", 2, id="keywords_are_case_sensitive"),
]


@pytest.mark.parametrize("source, expected_line", SYNTAX_ERRORS)
def test_syntax_errors_report_the_right_line(source, expected_line):
    with pytest.raises(UnexpectedInput) as error:
        parser.parse(source)
    assert error.value.line == expected_line

def test_strategy_without_rules_is_accepted_by_parser():
    strategy = parse_strategy("STRATEGY Vuota")
    assert strategy.entry_rules == []
    assert strategy.exit_rules == []
    assert strategy.sizing is None

def test_empty_strategy_reports_both_errors():
    errors = validate(parse_strategy("STRATEGY Vuota"))
    assert len(errors) == 2
    
def test_empty_text_is_rejected():
    with pytest.raises(UnexpectedInput):
        parser.parse("")


# --- 4. Forma del parse tree -------------------------------------------------

def test_tree_has_the_expected_rules():
    tree = parser.parse(MEAN_REVERSION)
    assert len(list(tree.find_data("entry_rule"))) == 2
    assert len(list(tree.find_data("exit_rule"))) == 1
    assert len(list(tree.find_data("size_rule"))) == 1


def test_tree_tells_ma_and_zscore_apart():
    mean_reversion = parser.parse(MEAN_REVERSION)
    cross = parser.parse(MOVING_AVERAGE_CROSS)
    assert len(list(mean_reversion.find_data("zscore"))) == 3
    assert list(mean_reversion.find_data("ma")) == []
    assert len(list(cross.find_data("ma"))) == 4


def test_tree_keeps_the_action_word():
    tree = parser.parse(MEAN_REVERSION)
    actions = [str(a.children[0]) for a in tree.find_data("action")]
    assert actions == ["SHORT", "LONG"]


def test_tree_keeps_the_line_of_each_rule():
    # Servirà al transformer per riempire il campo `line` dei nodi.
    tree = parser.parse(MEAN_REVERSION)
    lines = [rule.meta.line for rule in tree.find_data("entry_rule")]
    assert lines == [2, 4]