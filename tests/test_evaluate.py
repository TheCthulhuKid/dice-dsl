from dice_dsl.lang.ast import BinaryOp, Dice, Negate, Number, Select
from dice_dsl.lang.evaluate import MAX_EXPLOSIONS, DiceRoll, Die, Result, evaluate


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

    assert result == Result(total=11, rolls=(DiceRoll(Dice(3, 6), (Die(4), Die(2), Die(5))),))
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

    assert result.rolls == (
        DiceRoll(Dice(2, 6), (Die(3), Die(5))),
        DiceRoll(Dice(1, 4), (Die(2),)),
    )


def test_keep_highest_drops_the_rest():
    result = evaluate(Dice(2, 20, select=Select("kh", 1)), ScriptedRng(7, 15))

    assert result.rolls[0].rolled == (Die(7, dropped=True), Die(15))
    assert result.total == 15


def test_keep_lowest_drops_the_rest():
    result = evaluate(Dice(2, 20, select=Select("kl", 1)), ScriptedRng(7, 15))

    assert result.rolls[0].rolled == (Die(7), Die(15, dropped=True))
    assert result.total == 7


def test_drop_highest_marks_the_die_it_dropped():
    result = evaluate(Dice(4, 6, select=Select("dh", 1)), ScriptedRng(3, 6, 2, 5))

    assert result.rolls[0].rolled == (Die(3), Die(6, dropped=True), Die(2), Die(5))
    assert result.total == 10


def test_drop_lowest_marks_the_die_it_dropped():
    result = evaluate(Dice(4, 6, select=Select("dl", 1)), ScriptedRng(3, 6, 2, 5))

    assert result.rolls[0].rolled == (Die(3), Die(6), Die(2, dropped=True), Die(5))
    assert result.total == 14


def test_exploding_die_rolls_again_on_its_maximum():
    result = evaluate(Dice(2, 6, explode=True), ScriptedRng(6, 3, 4))

    assert result.rolls[0].rolled == (Die(6, exploded=True), Die(3), Die(4))
    assert result.total == 13


def test_explosions_stop_at_the_cap():
    endless_sixes = ScriptedRng(*[6] * (MAX_EXPLOSIONS + 10))

    result = evaluate(Dice(1, 6, explode=True), endless_sixes)

    assert len(result.rolls[0].rolled) == 1 + MAX_EXPLOSIONS


def test_explode_then_drop_lowest_work_together():
    tree = Dice(4, 6, explode=True, select=Select("dl", 1))

    result = evaluate(tree, ScriptedRng(6, 1, 3, 4, 5))

    assert result.rolls[0].rolled == (
        Die(6, exploded=True),
        Die(1, dropped=True),
        Die(3),
        Die(4),
        Die(5),
    )
    assert result.total == 18
