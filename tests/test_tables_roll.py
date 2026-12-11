from fakes import ScriptedRng

from dice_dsl.tables.parser import Entry, Table
from dice_dsl.tables.roll import pick


def test_pick_respects_weights():
    dogs, empty, nothing = Entry(3, "stray dogs"), Entry(2, "an empty street"), Entry(1, "nothing moves")
    table = Table("encounter", (dogs, empty, nothing))
    rng = ScriptedRng(1, 3, 4, 5, 6)

    picked = [pick(table, rng) for _ in range(5)]

    assert picked == [dogs, dogs, empty, empty, nothing]
    assert rng.asked == [(1, 6)] * 5
