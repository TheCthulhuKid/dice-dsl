from collections.abc import Sequence

from dice_dsl.tables.errors import Position
from dice_dsl.tables.parser import Entry, Table, check_entries, check_name, check_weight, entry_parts
from dice_dsl.tables.resolve import resolve

type Row = tuple[int, str]


def build_table(name: str, rows: Sequence[Row]) -> Table:
    """Return the table with this name and one entry per row, checked as the parser checks a file.

    Raises `TableSyntaxError` for a name, a weight or a text a table file could not hold, and for no
    rows at all. A row's error has the row's number as its line, counted from 1, and its column is the
    column in that row's text. The name and a missing row are reported at line 1, column 1.
    """
    start = Position(1, 1)
    name = name.strip()
    check_name(name, start)
    entries = []
    for row_no, (weight, text) in enumerate(rows, start=1):
        row_pos = Position(row_no, 1)
        check_weight(weight, row_pos)
        entries.append(Entry(weight=weight, parts=entry_parts(text.strip(), pos=row_pos), pos=row_pos))
    check_entries(entries, start)
    return Table(name, tuple(entries))


def add_table(tables: Sequence[Table], new_table: Table) -> list[Table]:
    """Return a new list of the tables with `new_table` at its end, after `resolve` has accepted them.

    Raises what `resolve` raises: `TableSyntaxError` for a name one of the tables already has, and
    `UnknownTableError` or `CycleError` for a reference in the new table that leads nowhere or back
    to the table itself. `tables` is left as it was.
    """
    combined = [*tables, new_table]
    resolve(combined)
    return combined
