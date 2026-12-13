import pytest

from dice_dsl.tables.errors import Position, TableSyntaxError, UnknownTableError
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
