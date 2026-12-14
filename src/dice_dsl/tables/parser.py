from collections.abc import Iterator
from dataclasses import dataclass, field

from dice_dsl.tables.errors import Position, TableSyntaxError
from dice_dsl.tables.template import Part, like_dice, parse_template

TABLE = "table"
END = "end"
SEPARATOR = "|"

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


def _header(raw: str, line_no: int) -> tuple[str, Position]:
    pos = Position(line=line_no, column=_column(raw))
    name = raw.strip().removeprefix(TABLE).strip()
    if not name:
        raise TableSyntaxError("A table name expected", pos)
    if like_dice(name):
        name_pos = Position(line=pos.line, column=len(raw.rstrip()) - len(name) + 1)
        raise TableSyntaxError("A table name cannot begin with a digit, '-' or '('", name_pos)
    return name, pos


def _entry(raw: str, line_no: int) -> Entry:
    before, sep, after = raw.partition(SEPARATOR)
    raw_pos = Position(line_no, _column(raw))
    if not sep:
        return Entry(weight=1, parts=parse_template(raw.strip(), raw_pos), pos=raw_pos)
    text_pos = Position(line_no, len(raw) - len(after.lstrip()) + 1)
    weight_text = before.strip()
    if not weight_text.isdecimal():
        raise TableSyntaxError("A numeric weight was expected", raw_pos)
    weight = int(weight_text)
    if weight == 0:
        raise TableSyntaxError("A weight must be greater than 0", raw_pos)
    text = after.strip()
    if not text:
        raise TableSyntaxError("A text was expected for the entry", text_pos)
    return Entry(weight=weight, parts=parse_template(text, text_pos), pos=text_pos)


def _table(name: str, pos: Position, lines: Iterator[Line]) -> Table:
    entries = []
    for line_no, raw in lines:
        if _is_header(raw):
            break
        if raw.strip() == END:
            if not entries:
                raise TableSyntaxError("No entries found for the table", pos)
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
