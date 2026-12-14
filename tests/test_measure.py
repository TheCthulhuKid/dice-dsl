from typing import NamedTuple

import pytest
from click.testing import CliRunner

from dice_dsl.ask.measure import Result, Tally, by_category, format_table, measure, measure_command, tally
from dice_dsl.ask.model import DiceModel, ModelConfig
from dice_dsl.ask.train import save_model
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

HELD_OUT = (
    '{"request": "two d10, keep the best", "accepted": ["2d10kh1"], "category": "natural"}\n'
    '{"request": "rol 3d6", "accepted": ["3d6"], "category": "typos"}\n'
)
PAIRS = '{"text": "roll three d6", "notation": "3d6"}\n'


@pytest.fixture
def model_file(tmp_path):
    """An untrained model, small enough to load and ask in milliseconds."""
    tiny = ModelConfig(context=96, width=32, layers=2, heads=2)
    path = tmp_path / "model.pt"
    save_model(DiceModel(tiny), path)
    return path


class Printed(NamedTuple):
    out: str
    err: str


@pytest.fixture
def run(tmp_path, model_file):
    """Run the command on a file with the given text; return the exit code and what was printed."""

    def run_measure(text: str, *flags: str) -> tuple[int, Printed]:
        file = tmp_path / "requests.jsonl"
        file.write_text(text)
        result = CliRunner().invoke(measure_command, [str(file), "--model", str(model_file), *flags])
        return result.exit_code, Printed(result.stdout, result.stderr)

    return run_measure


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


def test_measure_prints_the_table_for_a_held_out_file(run):
    code, printed = run(HELD_OUT)

    assert code == 0
    natural, typos, total = (row.split() for row in printed.out.splitlines()[-3:])
    assert (natural[0], typos[0], total[0]) == ("natural", "typos", "all")
    assert total[1].endswith("/2")


def test_pairs_flag_reads_a_file_of_pairs(run):
    code, printed = run(PAIRS, "--pairs")

    assert code == 0
    assert printed.out.splitlines()[-2].split()[0] == "validation"


def test_a_pairs_file_without_the_flag_fails_with_a_message(run):
    code, printed = run(PAIRS)

    assert code == 1
    assert len(printed.err.splitlines()) == 1


def test_a_held_out_file_with_the_pairs_flag_fails_with_a_message(run):
    code, printed = run(HELD_OUT, "--pairs")

    assert code == 1
    assert len(printed.err.splitlines()) == 1


def test_a_file_of_the_wrong_shape_is_named_by_its_path(run, tmp_path):
    code, printed = run(PAIRS)

    assert printed.err.startswith(f"{tmp_path / 'requests.jsonl'}:")
