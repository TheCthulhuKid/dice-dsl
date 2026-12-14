from dice_dsl.lang.ast import Dice
from dice_dsl.tables.parser import Entry, Table, parse_tables
from dice_dsl.tables.printer import to_text
from dice_dsl.tables.template import DicePart, Literal, TableRef

RUMOUR = Table(
    "rumour",
    (
        Entry(2, (Literal("the bridge toll doubles in "), DicePart(Dice(1, 4)), Literal(" days"))),
        Entry(1, (TableRef("weather"), Literal(" is coming, says everyone"))),
    ),
)

RUMOUR_TEXT = """\
table rumour
  2 | the bridge toll doubles in {1d4} days
  1 | {weather} is coming, says everyone
end
"""


def test_prints_a_table_with_weights_and_braces():
    assert to_text([RUMOUR]) == RUMOUR_TEXT


def test_tables_are_separated_by_a_blank_line():
    assert to_text([RUMOUR, RUMOUR]) == RUMOUR_TEXT + "\n" + RUMOUR_TEXT


def test_printed_tables_parse_back_to_the_same_tables():
    fork = Table("fork", (Entry(1, (Literal("left | right"),)), Entry(3, (Literal("straight on"),))))

    assert parse_tables(to_text([RUMOUR, fork])) == [RUMOUR, fork]
