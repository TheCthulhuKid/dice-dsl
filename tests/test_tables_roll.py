from fakes import ScriptedRng

from dice_dsl.lang.ast import BinaryOp, Dice, Number
from dice_dsl.tables.parser import Entry, Table
from dice_dsl.tables.roll import pick, roll
from dice_dsl.tables.template import DicePart, Literal


def entry(weight: int, text: str) -> Entry:
    return Entry(weight, (Literal(text),))


def test_pick_respects_weights():
    dogs, empty, nothing = entry(3, "stray dogs"), entry(2, "an empty street"), entry(1, "nothing moves")
    table = Table("encounter", (dogs, empty, nothing))
    rng = ScriptedRng(1, 3, 4, 5, 6)

    picked = [pick(table, rng) for _ in range(5)]

    assert picked == [dogs, dogs, empty, empty, nothing]
    assert rng.asked == [(1, 6)] * 5


def test_dice_in_braces_is_rolled():
    dogs = DicePart(BinaryOp("+", Dice(1, 4), Number(1)))
    table = Table("encounter", (Entry(1, (Literal("a pack of "), dogs, Literal(" stray dogs"))),))
    rng = ScriptedRng(1, 3)

    assert roll(table, rng) == "a pack of 4 stray dogs"
    assert rng.asked == [(1, 1), (1, 4)]
