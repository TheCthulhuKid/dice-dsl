import pytest

from dice_dsl.tables.parser import Position, TableSyntaxError
from dice_dsl.tables.template import Brace, Literal, split_template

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
