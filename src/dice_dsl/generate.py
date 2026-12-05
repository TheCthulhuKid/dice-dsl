import random

from dice_dsl.ast import BinaryOp, Dice, Expr, Number, Select

SIDES: tuple[int, ...] = (4, 6, 8, 10, 12, 20, 100)
MAX_COUNT: int = 15
MAX_MODIFIER: int = 10
MODIFIER_CHANCE: float = 0.4
SELECT_CHANCE: float = 0.2


def random_roll(rng: random.Random) -> Expr:
    """Generate a random dice generating count, sides, selectors and modifiers."""
    dice = _random_dice(rng)
    if rng.random() > MODIFIER_CHANCE:
        return dice
    modifier = Number(value=rng.randint(1, MAX_MODIFIER))
    op = rng.choice(["+", "-"])
    return BinaryOp(op=op, left=dice, right=modifier)


def _random_dice(rng: random.Random) -> Dice:
    sides = rng.choice(SIDES)
    count = rng.randint(1, MAX_COUNT)
    selector = _random_select(rng, count)
    return Dice(count=count, sides=sides, select=selector)


def _random_select(rng: random.Random, dice_count: int) -> Select | None:
    if rng.random() > SELECT_CHANCE or dice_count == 1:
        return None
    selector = rng.choice(["kh", "kl", "dh", "dl"])
    count = rng.randint(1, dice_count - 1)
    return Select(kind=selector, count=count)
