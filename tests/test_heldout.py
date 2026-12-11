import io
import json
import random
from pathlib import Path

import pytest

from dice_dsl.corpus.dataset import CATEGORIES, HeldOutError, HeldOutLine, load_held_out, make_pairs
from dice_dsl.lang.parser import parse

HELD_OUT = Path(__file__).parent.parent / "heldout"
# As many draws as make-data makes by default, so the check sees what training sees.
DRAWS = 50_000


def held_out(name: str) -> list[HeldOutLine]:
    with open(HELD_OUT / name) as file:
        return load_held_out(file)


def as_compared(sentence: str) -> str:
    """Return a sentence without the differences that do not make it a new wording."""
    return " ".join(sentence.casefold().split())


def test_a_line_loads_with_its_request_accepted_and_category():
    line = {"request": "four d6, lose the worst", "accepted": ["4d6dl1", "4d6kh3"], "category": CATEGORIES[0]}

    loaded = load_held_out(io.StringIO(json.dumps(line) + "\n"))

    assert loaded == [
        HeldOutLine(request="four d6, lose the worst", accepted=("4d6dl1", "4d6kh3"), category=CATEGORIES[0])
    ]


def test_a_line_without_a_category_raises():
    for line in (
        {"request": "d20", "accepted": ["1d20"]},
        {"request": "d20", "accepted": ["1d20"], "category": ""},
    ):
        with pytest.raises(HeldOutError):
            load_held_out(io.StringIO(json.dumps(line) + "\n"))


def test_a_line_without_an_accepted_expression_raises():
    # The second line forgot its brackets, which would otherwise load as one expression per letter.
    for accepted in ([], "1d20"):
        line = {"request": "d20", "accepted": accepted, "category": CATEGORIES[0]}
        with pytest.raises(HeldOutError):
            load_held_out(io.StringIO(json.dumps(line) + "\n"))


def test_each_file_holds_its_number_of_lines():
    assert len(held_out("look.jsonl")) == 60
    assert len(held_out("score.jsonl")) == 30


def test_every_accepted_expression_parses():
    for line in held_out("look.jsonl") + held_out("score.jsonl"):
        for notation in line.accepted:
            parse(notation)


def test_no_request_is_in_both_files():
    look = {as_compared(line.request) for line in held_out("look.jsonl")}
    score = {as_compared(line.request) for line in held_out("score.jsonl")}

    assert not look & score


def test_no_request_is_in_the_generated_data():
    generated = {as_compared(pair.text) for pair in make_pairs(random.Random(1), DRAWS)}
    requests = {as_compared(line.request) for line in held_out("look.jsonl") + held_out("score.jsonl")}

    assert not requests & generated
