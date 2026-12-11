import pytest

from dice_dsl.tables.parser import Entry, Position, Table, TableSyntaxError, parse_tables

WEATHER = """\
table weather
  2 | rain
  1 | fog that costs you an hour
end
"""


def test_parses_table_name_and_entries():
    assert parse_tables(WEATHER) == [
        Table("weather", (Entry(2, "rain"), Entry(1, "fog that costs you an hour")))
    ]


def test_weight_defaults_to_one():
    (table,) = parse_tables("table street\n  nothing moves\nend\n")
    assert table.entries == (Entry(1, "nothing moves"),)


def test_missing_end_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables(WEATHER + "\ntable street\n  nothing moves\n")
    assert excinfo.value.pos == Position(line=6, column=1)
