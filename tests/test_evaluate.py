from dice_dsl.ast import BinaryOp, Dice, Negate, Number
from dice_dsl.evaluate import DiceRoll, Result, evaluate


class ScriptedRng:
    """Hands out the given dice in order and records each range it was asked for."""

    def __init__(self, *values: int) -> None:
        self._values = iter(values)
        self.asked: list[tuple[int, int]] = []

    def randint(self, a: int, b: int) -> int:
        self.asked.append((a, b))
        return next(self._values)


def test_three_d6_rolls_exactly_three_dice_and_sums_them():
    rng = ScriptedRng(4, 2, 5, 6)

    result = evaluate(Dice(3, 6), rng)

    assert result == Result(total=11, rolls=(DiceRoll(Dice(3, 6), (4, 2, 5)),))
    assert rng.asked == [(1, 6), (1, 6), (1, 6)]


def test_dice_and_arithmetic_combine_into_one_total():
    tree = BinaryOp("+", Dice(3, 6), Number(2))

    assert evaluate(tree, ScriptedRng(4, 2, 5)).total == 13


def test_arithmetic_without_dice_has_no_rolls():
    tree = BinaryOp("*", Negate(BinaryOp("-", Number(2), Number(5))), Number(4))

    assert evaluate(tree, ScriptedRng()) == Result(total=12, rolls=())


def test_rolls_are_kept_in_reading_order():
    tree = BinaryOp("+", Dice(2, 6), Dice(1, 4))

    result = evaluate(tree, ScriptedRng(3, 5, 2))

    assert result.rolls == (DiceRoll(Dice(2, 6), (3, 5)), DiceRoll(Dice(1, 4), (2,)))
