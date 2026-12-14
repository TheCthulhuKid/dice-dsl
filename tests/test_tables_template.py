import pytest

from dice_dsl.lang.ast import BinaryOp, Dice, Number
from dice_dsl.tables.errors import Position, TableSyntaxError
from dice_dsl.tables.template import Brace, DicePart, Literal, TableRef, parse_template, split_template

START = Position(line=3, column=7)


def test_splits_literals_and_braces():
    parts = split_template("a pack of {1d4+1} stray dogs", START)

    assert parts == (Literal("a pack of "), Brace("1d4+1"), Literal(" stray dogs"))
    assert parts[1].pos == Position(line=3, column=18)


def test_space_between_braces_is_kept():
    assert split_template("{1d6} {weather}", START) == (Brace("1d6"), Literal(" "), Brace("weather"))


def test_unclosed_brace_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        split_template("fog for {1d6 hours", START)
    assert excinfo.value.pos == Position(line=3, column=15)


def test_stray_closing_brace_is_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        split_template("fog for 1d6} hours", START)
    assert excinfo.value.pos == Position(line=3, column=18)


def test_dice_in_braces_is_parsed():
    dogs = DicePart(BinaryOp("+", Dice(1, 4), Number(1)))

    assert parse_template("a pack of {1d4+1} stray dogs", START) == (
        Literal("a pack of "),
        dogs,
        Literal(" stray dogs"),
    )


def test_a_name_in_braces_is_a_table_reference():
    parts = parse_template("{weather}, and the street is empty", START)

    assert parts == (TableRef("weather"), Literal(", and the street is empty"))
    assert parts[0].pos == Position(line=3, column=8)


def test_spaces_around_a_table_name_are_ignored():
    (ref,) = parse_template("{ weather }", START)

    assert ref == TableRef("weather")
    assert ref.pos == Position(line=3, column=9)


def test_empty_braces_are_an_error():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_template("fog for {} hours", START)
    assert excinfo.value.pos == Position(line=3, column=16)


def test_dice_error_reports_position_in_the_table_file():
    with pytest.raises(TableSyntaxError) as excinfo:
        parse_template("fog for {2d6kh5} hours", START)
    assert excinfo.value.pos == Position(line=3, column=21)
