from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field

from dice_dsl.tables.errors import Position, TableSyntaxError
from dice_dsl.tables.template import Part, like_dice, parse_template

TABLE = "table"
END = "end"
SEPARATOR = "|"
DEFAULT_WEIGHT = 1

type Line = tuple[int, str]


@dataclass(frozen=True)
class Entry:
    weight: int
    parts: tuple[Part, ...]
    pos: Position = field(compare=False, default=Position(1, 1))


@dataclass(frozen=True)
class Table:
    name: str
    entries: tuple[Entry, ...]
    pos: Position = field(compare=False, default=Position(1, 1))


def _is_header(raw: str) -> bool:
    return raw.split()[0] == TABLE


def _column(raw: str) -> int:
    return len(raw) - len(raw.lstrip()) + 1


def check_name(name: str, pos: Position) -> None:
    """Raise `TableSyntaxError` at `pos` for a table name that is empty or begins like dice."""
    if not name:
        raise TableSyntaxError("A table name expected", pos)
    if like_dice(name):
        raise TableSyntaxError("A table name cannot begin with a digit, '-' or '('", pos)


def check_weight(weight: int, pos: Position) -> None:
    """Raise `TableSyntaxError` at `pos` for a weight below 1."""
    if weight < 1:
        raise TableSyntaxError("A weight must be greater than 0", pos)


def entry_parts(text: str, pos: Position) -> tuple[Part, ...]:
    """Return the parts of an entry's text, which begins at `pos`.

    Raises `TableSyntaxError` for an empty text, at `pos`, and for a broken brace or dice that do not
    parse, at the position of the mistake.
    """
    if not text:
        raise TableSyntaxError("A text was expected for the entry", pos)
    return parse_template(text, pos)


def check_entries(entries: Sequence[Entry], pos: Position) -> None:
    """Raise `TableSyntaxError` at `pos` for a table with no entries."""
    if not entries:
        raise TableSyntaxError("No entries found for the table", pos)


def _header(raw: str, line_no: int) -> tuple[str, Position]:
    pos = Position(line=line_no, column=_column(raw))
    name = raw.strip().removeprefix(TABLE).strip()
    name_pos = Position(line=pos.line, column=len(raw.rstrip()) - len(name) + 1)
    check_name(name, name_pos)
    return name, pos


def _entry(raw: str, line_no: int) -> Entry:
    before, sep, after = raw.partition(SEPARATOR)
    raw_pos = Position(line_no, _column(raw))
    if not sep:
        return Entry(weight=DEFAULT_WEIGHT, parts=entry_parts(raw.strip(), raw_pos), pos=raw_pos)
    text_pos = Position(line_no, len(raw) - len(after.lstrip()) + 1)
    weight_text = before.strip()
    if not weight_text.isdecimal():
        raise TableSyntaxError("A numeric weight was expected", raw_pos)
    weight = int(weight_text)
    check_weight(weight, raw_pos)
    text = after.strip()
    return Entry(weight=weight, parts=entry_parts(text, text_pos), pos=text_pos)


def _table(name: str, pos: Position, lines: Iterator[Line]) -> Table:
    entries = []
    for line_no, raw in lines:
        if _is_header(raw):
            break
        if raw.strip() == END:
            check_entries(entries, pos)
            return Table(name, tuple(entries), pos)
        entries.append(_entry(raw, line_no))
    raise TableSyntaxError("No end provided", pos)


def parse_tables(source: str) -> list[Table]:
    numbered = enumerate(source.splitlines(), start=1)
    lines = ((line_no, raw) for line_no, raw in numbered if raw.strip())
    tables = []
    for line_no, raw in lines:
        if _is_header(raw):
            name, pos = _header(raw, line_no)
            tables.append(_table(name, pos, lines))
        else:
            raise TableSyntaxError("A 'table <name>' line was expected", Position(line_no, _column(raw)))
    return tables
