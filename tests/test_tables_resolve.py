import pytest

from dice_dsl.tables.errors import CycleError, Position, TableSyntaxError, UnknownTableError
from dice_dsl.tables.parser import Entry, Table
from dice_dsl.tables.resolve import resolve
from dice_dsl.tables.template import Literal, Part, TableRef


def table(name: str, part: Part, pos: Position = Position(1, 1)) -> Table:
    return Table(name, (Entry(1, (part,)),), pos)


WEATHER = table("weather", Literal("rain"))


def test_a_table_may_be_used_before_it_is_defined():
    street = table("street", TableRef("weather"))

    assert resolve([street, WEATHER]) == {"street": street, "weather": WEATHER}


def test_unknown_table_is_an_error_with_a_suggestion():
    street = table("street", TableRef("wether", Position(line=2, column=8)))

    with pytest.raises(UnknownTableError) as excinfo:
        resolve([street, WEATHER])
    assert excinfo.value.pos == Position(line=2, column=8)
    assert excinfo.value.name == "wether"
    assert excinfo.value.suggestion == "weather"


def test_duplicate_table_name_is_an_error():
    again = table("weather", Literal("fog"), Position(line=5, column=1))

    with pytest.raises(TableSyntaxError) as excinfo:
        resolve([WEATHER, again])
    assert excinfo.value.pos == Position(line=5, column=1)


def test_direct_cycle_is_an_error():
    again = table("again", TableRef("again"))

    with pytest.raises(CycleError) as excinfo:
        resolve([again])
    assert excinfo.value.path == ("again", "again")


def test_indirect_cycle_names_the_path():
    north = table("north", TableRef("east"))
    east = table("east", TableRef("south"))
    south = table("south", TableRef("north", Position(line=10, column=4)))

    with pytest.raises(CycleError) as excinfo:
        resolve([north, east, south])
    assert excinfo.value.path == ("north", "east", "south", "north")
    assert excinfo.value.pos == Position(line=10, column=4)


def test_two_references_to_one_table_are_not_a_cycle():
    street = table("street", TableRef("weather"))
    alley = table("alley", TableRef("weather"))

    assert resolve([street, alley, WEATHER]) == {"street": street, "alley": alley, "weather": WEATHER}


def test_a_table_leading_into_a_cycle_is_not_in_the_path():
    street = table("street", TableRef("north"))
    north = table("north", TableRef("south"))
    south = table("south", TableRef("north"))

    with pytest.raises(CycleError) as excinfo:
        resolve([street, north, south])
    assert excinfo.value.path == ("north", "south", "north")
