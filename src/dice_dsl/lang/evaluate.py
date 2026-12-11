from collections.abc import Callable
from dataclasses import dataclass, replace
from operator import add, mul, sub
from typing import NamedTuple, Protocol

from dice_dsl.lang.ast import BinaryOp, Dice, Expr, Negate, Number, Select

OPERATIONS: dict[str, Callable[[int, int], int]] = {
    "+": add,
    "-": sub,
    "*": mul,
}
MAX_EXPLOSIONS = 100


class DropRule(NamedTuple):
    from_high: bool
    count_is_kept: bool


DROP_RULES: dict[str, DropRule] = {
    "kh": DropRule(from_high=False, count_is_kept=True),
    "kl": DropRule(from_high=True, count_is_kept=True),
    "dh": DropRule(from_high=True, count_is_kept=False),
    "dl": DropRule(from_high=False, count_is_kept=False),
}


class Rng(Protocol):
    def randint(self, a: int, b: int) -> int: ...


@dataclass(frozen=True)
class Die:
    value: int
    dropped: bool = False
    exploded: bool = False


@dataclass(frozen=True)
class DiceRoll:
    dice: Dice
    rolled: tuple[Die, ...]


@dataclass(frozen=True)
class Result:
    total: int
    rolls: tuple[DiceRoll, ...]


def _roll_one(sides: int, explode: bool, rng: Rng) -> list[Die]:
    dice: list[Die] = []
    while True:
        value = rng.randint(1, sides)
        explodes = explode and value == sides and len(dice) < MAX_EXPLOSIONS
        dice.append(Die(value=value, exploded=explodes))
        if not explodes:
            return dice


def _mark_dropped(rolled: list[Die], select: Select | None) -> list[Die]:
    if select is None:
        return rolled
    rule = DROP_RULES[select.kind]
    how_many = len(rolled) - select.count if rule.count_is_kept else select.count
    order = sorted(range(len(rolled)), key=lambda i: rolled[i].value, reverse=rule.from_high)
    to_drop = set(order[:how_many])
    return [replace(die, dropped=True) if index in to_drop else die for index, die in enumerate(rolled)]


def evaluate(expr: Expr, rng: Rng) -> Result:
    """Roll the tree and return its total, with every die of each dice term in reading order.

    All dice come from `rng`, so a seeded or scripted generator repeats the same result. The tree is
    trusted to be one `parse` could build: a hand-built `Dice(0, 6)` is not rejected.
    """
    match expr:
        case Number(value):
            return Result(total=value, rolls=())
        case Negate(operand):
            inner = evaluate(operand, rng)
            return Result(total=-inner.total, rolls=inner.rolls)
        case BinaryOp(op, left, right):
            l_result = evaluate(left, rng)
            r_result = evaluate(right, rng)
            total = OPERATIONS[op](l_result.total, r_result.total)
            return Result(total=total, rolls=(*l_result.rolls, *r_result.rolls))
        case Dice(count, sides, explode, select):
            roll_values = _mark_dropped([*_roll_one(sides, explode, rng) for _ in range(count)], select)
            return Result(
                total=sum(die.value for die in roll_values if not die.dropped),
                rolls=(DiceRoll(dice=expr, rolled=tuple(roll_values)),),
            )
        case _:
            raise ValueError("Unknown expression")
