import pytest
from grammar_checker import grammar_accepts

from dice_dsl.lang.parser import parse
from dice_dsl.lang.tokens import DiceSyntaxError

# Standard spelling only, as the printer writes it: the grammar is not meant to take `4D6` or `4d6+2`.
VALID = [
    "2",
    "4d6",
    "10d10",
    "4d6!",
    "2d20kh1",
    "4d6!dl1",
    "4d6dl1 + 2",
    "2d20kl1 + 10",
    "4d6dh1 - 0",
    "2d6 * 2 - 1",
    "-1d4",
    "1d6 - -2",
    "--2",
    "(1d6 + 2) * 3",
]

INVALID = [
    "",
    "d6",
    "4d",
    "0d6",
    "4d1",
    "4d6dl",
    "4d6dl1!",
    "4d6kh2dl1",
    "4d6!4d6",
    "4d6-",
    "1d6 +",
    "1d6 + ",
    "1d6 + * 2",
    "(1d6 + 2",
    "roll 4d6",
]


def test_grammar_accepts_what_the_parser_accepts():
    for text in VALID:
        parse(text)
        assert grammar_accepts(text), text


def test_grammar_rejects_what_the_parser_rejects():
    for text in INVALID:
        with pytest.raises(DiceSyntaxError):
            parse(text)
        assert not grammar_accepts(text), text
