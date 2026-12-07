import random

from dice_dsl.corpus.generate import COUNT_WEIGHTS, MAX_MODIFIER, SIDES, random_roll
from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Number
from dice_dsl.lang.parser import parse
from dice_dsl.lang.printer import to_text


def rolls(seed: int) -> list[Expr]:
    rng = random.Random(seed)
    return [random_roll(rng) for _ in range(500)]


def dice_of(roll: Expr) -> Expr:
    """Return what should be the one dice term of a version 1 roll."""
    return roll.left if isinstance(roll, BinaryOp) else roll


def test_generated_rolls_print_and_parse_back_to_themselves():
    for roll in rolls(seed=1):
        assert parse(to_text(roll)) == roll, to_text(roll)


def test_same_seed_gives_the_same_rolls():
    assert rolls(seed=2) == rolls(seed=2)
    assert rolls(seed=2) != rolls(seed=3)


def test_every_version_one_feature_turns_up():
    made = rolls(seed=4)
    dice = [dice_of(roll) for roll in made]

    assert {term.sides for term in dice} == set(SIDES)
    assert {term.select.kind for term in dice if term.select} == {"kh", "kl", "dh", "dl"}
    assert {roll.op for roll in made if isinstance(roll, BinaryOp)} == {"+", "-"}
    assert any(roll == Dice(roll.count, roll.sides) for roll in made if isinstance(roll, Dice))


def test_generated_rolls_stay_inside_version_one():
    for roll in rolls(seed=5):
        term = dice_of(roll)
        assert isinstance(term, Dice), to_text(roll)
        assert not term.explode, to_text(roll)
        assert 1 <= term.count <= len(COUNT_WEIGHTS) and term.sides in SIDES, to_text(roll)
        assert term.select is None or 1 <= term.select.count < term.count, to_text(roll)
        if isinstance(roll, BinaryOp):
            assert roll.op in ("+", "-"), to_text(roll)
            assert isinstance(roll.right, Number) and 1 <= roll.right.value <= MAX_MODIFIER, to_text(roll)
