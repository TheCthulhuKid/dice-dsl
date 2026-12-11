import random

from dice_dsl.lang.ast import SELECT_KINDS, BinaryOp, Dice, Expr, Number, Select

SIDES: tuple[int, ...] = (4, 6, 8, 10, 12, 20, 100)
COUNT_WEIGHTS: tuple[int, ...] = (10, 10, 8, 8, 6, 6, 1, 1, 1, 1, 1, 1, 1, 1, 1)
MAX_MODIFIER: int = 10
MODIFIER_CHANCE: float = 0.4
SELECT_CHANCE: float = 0.2


def random_roll(rng: random.Random) -> Expr:
    """Return one Dice term either alone or with a modifier."""
    dice = _random_dice(rng)
    if rng.random() > MODIFIER_CHANCE:
        return dice
    modifier = Number(value=rng.randint(1, MAX_MODIFIER))
    op = rng.choice(["+", "-"])
    return BinaryOp(op=op, left=dice, right=modifier)


def _random_dice(rng: random.Random) -> Dice:
    sides = rng.choice(SIDES)
    counts = range(1, len(COUNT_WEIGHTS) + 1)
    (count,) = rng.choices(counts, weights=COUNT_WEIGHTS)
    select = _random_select(rng, count)
    return Dice(count=count, sides=sides, select=select)


def _random_select(rng: random.Random, dice_count: int) -> Select | None:
    if rng.random() > SELECT_CHANCE or dice_count == 1:
        return None
    kind = rng.choice(SELECT_KINDS)
    possible = range(1, dice_count)
    weights = [1 / number**2 for number in possible]
    (count,) = rng.choices(possible, weights=weights)
    return Select(kind=kind, count=count)
