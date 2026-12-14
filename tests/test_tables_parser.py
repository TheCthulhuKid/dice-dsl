import pytest

from dice_dsl.tables.errors import Position, TableSyntaxError
from dice_dsl.tables.parser import Entry, Table, parse_tables
from dice_dsl.tables.template import Literal

WEATHER = """\
table weather
  2 | rain
  1 | fog that costs you an hour
end
"""


def test_parses_table_name_and_entries():
    rain = Entry(2, (Literal("rain"),))
    fog = Entry(1, (Literal("fog that costs you an hour"),))
    assert parse_tables(WEATHER) == [Table("weather", (rain, fog))]


def test_weight_defaults_to_one():
    (table,) = parse_tables("table street\n  nothing moves\nend\n")
    assert table.entries == (Entry(1, (Literal("nothing moves"),)),)


def test_missing_end_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables(WEATHER + "\ntable street\n  nothing moves\n  a dog barks\n")
    assert excinfo.value.pos == Position(line=6, column=1)


def test_table_inside_a_table_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables("\ntable street\n  nothing moves\n" + WEATHER)
    assert excinfo.value.pos == Position(line=2, column=1)


def test_table_name_that_reads_as_dice_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables("table 2nd\n  rain\nend\n")
    assert excinfo.value.pos == Position(line=1, column=7)


def test_weight_that_is_not_a_number_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables("table weather\n  many | rain\nend\n")
    assert excinfo.value.pos == Position(line=2, column=3)


def test_zero_weight_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables("table weather\n  2 | rain\n  0 | fog\nend\n")
    assert excinfo.value.pos == Position(line=3, column=3)


def test_table_without_entries_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables(WEATHER + "\ntable street\nend\n")
    assert excinfo.value.pos == Position(line=6, column=1)


def test_entry_outside_a_table_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables(WEATHER + "  nothing moves\n")
    assert excinfo.value.pos == Position(line=5, column=3)


def test_dice_error_in_a_file_points_at_the_dice():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_tables("table weather\n  2 | fog for {2d6kh5} hours\nend\n")
    assert excinfo.value.pos == Position(line=2, column=21)


def test_entry_position_is_where_its_text_starts():
    (table,) = parse_tables(WEATHER)
    assert table.entries[0].pos == Position(line=2, column=7)
