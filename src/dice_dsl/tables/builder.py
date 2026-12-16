import functools
import sys
from collections.abc import Callable, Iterable, Sequence

from dice_dsl.tables.errors import Position, TableSyntaxError, detail
from dice_dsl.tables.parser import (
    DEFAULT_WEIGHT,
    Entry,
    Table,
    check_entries,
    check_name,
    check_weight,
    entry_parts,
)
from dice_dsl.tables.resolve import resolve

type Prompt = Callable[[str], str]
type Row = tuple[int, str]


def _refuse(error: TableSyntaxError) -> None:
    lines = [error.message, detail(error)]
    print("\n".join(f"  {line}" for line in lines if line is not None), file=sys.stderr)


def _ask_until[T](prompt: Prompt, question: str, accept: Callable[[str], T]) -> T:
    while True:
        answer = prompt(question)
        try:
            return accept(answer)
        except TableSyntaxError as error:
            _refuse(error)


def _check_fit(tables: Sequence[Table], draft: Table) -> None:
    """Raise what `add_table` raises if `draft` does not fit in with `tables`."""
    add_table(tables, draft)


def accepted_name(answer: str, tables: Sequence[Table]) -> str:
    """Return the name without the spaces around it, if a new table among `tables` may have it.

    Raises `TableSyntaxError` for a name a table file could not hold or one of the tables has.
    """
    name = answer.strip()
    pos = Position(1, 1)
    check_name(name, pos)
    _check_fit(tables, Table(name, ()))
    return name


def _weight(answer: str) -> int:
    weight_str = answer.strip()
    if not weight_str:
        return DEFAULT_WEIGHT
    pos = Position(1, 1)
    try:
        weight = int(weight_str)
    except ValueError as error:
        raise TableSyntaxError("A weight must be a number", pos) from error
    check_weight(weight, pos)
    return weight


def rows_from_lines(lines: Iterable[str]) -> list[Row]:
    """Return one row per line that is not blank, for `build_table` to check.

    A line is `weight,text` when digits stand before its first comma, and otherwise it is all text
    at the default weight, so a comma inside an entry is kept. Nothing is refused here: a weight of
    0 or an empty text is a row like any other.
    """
    rows = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        before, sep, after = stripped.partition(",")
        weight_text = before.strip()
        if sep and weight_text.isdecimal():
            rows.append((int(weight_text), after.strip()))
        else:
            rows.append((DEFAULT_WEIGHT, stripped))

    return rows


def ask_table(prompt: Prompt, tables: Sequence[Table]) -> Table:
    """Ask for a table's name, then for entries and their weights until an empty entry, and return it.

    `prompt` gets a question and returns the answer as typed. Every answer is checked at once, the
    name and each entry also against `tables`, the tables the file already has. A refused answer is
    reported on stderr and asked again, and what was accepted before is kept. An empty weight is 1.
    Raises `TableSyntaxError` when the first entry is left empty, since a table needs an entry.
    """
    name = _ask_until(prompt, "Table name", functools.partial(accepted_name, tables=tables))
    rows = []
    while True:
        text = prompt("Entry (empty line to finish)")
        if not text.strip():
            break
        trial_rows = [*rows, (DEFAULT_WEIGHT, text)]
        try:
            _check_fit(tables, build_table(name, trial_rows))
        except TableSyntaxError as error:
            _refuse(error)
            continue
        weight = _ask_until(prompt, f"Weight [{DEFAULT_WEIGHT}]", _weight)
        rows.append((weight, text))
    return build_table(name, rows)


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
