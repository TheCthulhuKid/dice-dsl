import pytest
from fakes import ScriptedPrompt

from dice_dsl.lang.ast import Dice
from dice_dsl.tables.builder import add_table, ask_table, build_table, rows_from_lines
from dice_dsl.tables.errors import Position, TableSyntaxError
from dice_dsl.tables.parser import Entry, Table
from dice_dsl.tables.template import DicePart, Literal, TableRef

WEATHER = Table("weather", (Entry(1, (Literal("rain"),)),))


def test_builds_a_table_from_a_name_and_rows():
    table = build_table("rumour", [(2, "the toll doubles in {1d4} days"), (1, "{weather} is coming")])

    toll = Entry(2, (Literal("the toll doubles in "), DicePart(Dice(1, 4)), Literal(" days")))
    weather = Entry(1, (TableRef("weather"), Literal(" is coming")))
    assert table == Table("rumour", (toll, weather))


def test_spaces_do_not_hide_a_name_that_reads_as_dice():
    with pytest.raises(TableSyntaxError):
        build_table(" 2nd", [(1, "rain")])


def test_a_row_with_a_broken_brace_is_refused():
    with pytest.raises(TableSyntaxError) as excinfo:
        build_table("rumour", [(1, "rain"), (2, "toll in {1d4 days")])
    assert excinfo.value.pos == Position(line=2, column=9)


def test_added_table_may_refer_to_an_existing_one():
    rumour = Table("rumour", (Entry(1, (TableRef("weather"), Literal(" is coming"))),))

    assert add_table([WEATHER], rumour) == [WEATHER, rumour]


def test_a_table_name_already_in_the_file_is_refused():
    with pytest.raises(TableSyntaxError):
        add_table([WEATHER], Table("weather", (Entry(1, (Literal("fog"),)),)))


def test_scripted_answers_build_the_table():
    prompt = ScriptedPrompt("rumour", "the toll doubles", "2", "{weather} is coming", "", "")

    toll = Entry(2, (Literal("the toll doubles"),))
    weather = Entry(1, (TableRef("weather"), Literal(" is coming")))
    assert ask_table(prompt, [WEATHER]) == Table("rumour", (toll, weather))


def test_a_refused_entry_is_asked_again(capsys):
    prompt = ScriptedPrompt("rumour", "rain", "", "toll in {1d4 days", "fog", "", "")

    table = ask_table(prompt, [])

    assert table == Table("rumour", (Entry(1, (Literal("rain"),)), Entry(1, (Literal("fog"),))))
    assert capsys.readouterr().err


def test_a_name_the_file_already_has_is_asked_again():
    prompt = ScriptedPrompt("weather", "rumour", "rain", "", "")

    assert ask_table(prompt, [WEATHER]).name == "rumour"


def test_one_entry_per_line_becomes_a_table():
    lines = ["a purse\n", "\n", "3,a ring\n", "a map, torn in half\n", "2,rats, {1d6} of them\n"]

    assert rows_from_lines(lines) == [
        (1, "a purse"),
        (3, "a ring"),
        (1, "a map, torn in half"),
        (2, "rats, {1d6} of them"),
    ]
