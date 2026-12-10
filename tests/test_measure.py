from dice_dsl.ask.measure import Result, Tally, by_category, format_table, measure, tally
from dice_dsl.ask.translate import TranslationError
from dice_dsl.corpus.dataset import HeldOutLine
from dice_dsl.corpus.scoring import Score
from dice_dsl.lang.ast import Expr
from dice_dsl.lang.parser import parse

RIGHT = Score(parses=True, matches=True)
WRONG = Score(parses=True, matches=False)
BROKEN = Score(parses=False, matches=False)

RESULTS = [
    Result("natural", RIGHT),
    Result("natural", WRONG),
    Result("typos", RIGHT),
    Result("natural", BROKEN),
]


def always(answer: str):
    """A fake translate that gives the tree of `answer`, whatever the request."""
    return lambda request: parse(answer)


def never(request: str) -> Expr:
    """A fake translate that has no usable answer."""
    raise TranslationError("no answer")


def test_a_matching_answer_parses_and_matches():
    lines = [HeldOutLine("two d10, keep the best", ("2d10kh1", "2d10dl1"), "natural")]

    assert measure(lines, always("2d10dl1")) == [Result("natural", RIGHT)]


def test_a_request_that_does_not_translate_scores_nothing():
    lines = [HeldOutLine("what is for dinner", ("1d6",), "wordy")]

    assert measure(lines, never) == [Result("wordy", BROKEN)]


def test_tally_counts_lines_parses_and_matches():
    assert tally(RESULTS) == Tally(count=4, parsed=3, matched=2)


def test_by_category_gives_one_tally_per_category():
    assert by_category(RESULTS) == {
        "natural": Tally(count=3, parsed=2, matched=1),
        "typos": Tally(count=1, parsed=1, matched=1),
    }


def test_table_shows_each_category_and_the_total():
    table = format_table(
        {"natural": Tally(count=6, parsed=5, matched=4)}, Tally(count=30, parsed=27, matched=15)
    )

    natural, total = table.splitlines()[-2:]
    assert natural.split() == ["natural", "5/6", "83%", "4/6", "67%"]
    assert total.split() == ["all", "27/30", "90%", "15/30", "50%"]
