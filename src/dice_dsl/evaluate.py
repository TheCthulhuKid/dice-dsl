from dataclasses import dataclass
from operator import add, mul, sub
from typing import Protocol

from dice_dsl.ast import BinaryOp, Dice, Expr, Negate, Number

OPERATIONS = {
    "+": add,
    "-": sub,
    "*": mul,
}


class Rng(Protocol):
    def randint(self, a: int, b: int) -> int: ...


@dataclass(frozen=True)
class DiceRoll:
    dice: Dice
    values: tuple[int, ...]


@dataclass(frozen=True)
class Result:
    total: int
    rolls: tuple[DiceRoll, ...]


def evaluate(expr: Expr, rng: Rng) -> Result:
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
        case Dice(count, sides):
            roll_values = tuple(rng.randint(1, sides) for _ in range(count))
            return Result(total=sum(roll_values), rolls=(DiceRoll(dice=expr, values=roll_values),))
        case _:
            raise ValueError("Unknown expression")
