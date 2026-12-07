import random

from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Negate, Number, Select
from dice_dsl.lang.parser import parse
from dice_dsl.lang.printer import to_text


def random_dice(rng: random.Random) -> Dice:
    count = rng.randint(1, 6)
    select = Select(rng.choice(["kh", "kl", "dh", "dl"]), rng.randint(1, count))
    return Dice(count, rng.randint(2, 20), rng.choice([True, False]), rng.choice([select, None]))


def random_tree(rng: random.Random, depth: int) -> Expr:
    """Build a tree the parser could have produced, at most `depth` operations deep."""
    if depth == 0 or rng.random() < 0.3:
        return rng.choice([Number(rng.randint(0, 20)), random_dice(rng)])
    if rng.random() < 0.25:
        return Negate(random_tree(rng, depth - 1))
    return BinaryOp(rng.choice("+-*"), random_tree(rng, depth - 1), random_tree(rng, depth - 1))


def test_messy_and_tidy_spellings_print_the_same():
    assert to_text(parse("4D6 ! dl 1+2")) == "4d6!dl1 + 2"


def test_brackets_are_kept_only_where_they_change_the_tree():
    assert to_text(parse("(1 + 2) * 3")) == "(1 + 2) * 3"
    assert to_text(parse("(2 * 3) + 1")) == "2 * 3 + 1"
    assert to_text(parse("1 - (2 - 3)")) == "1 - (2 - 3)"
    assert to_text(parse("-(1 + 2)")) == "-(1 + 2)"


def test_printed_trees_parse_back_to_the_same_tree():
    rng = random.Random(7)

    for _ in range(300):
        tree = random_tree(rng, depth=4)
        assert parse(to_text(tree)) == tree, to_text(tree)
