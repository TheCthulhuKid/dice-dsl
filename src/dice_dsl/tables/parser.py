from collections.abc import Iterator
from dataclasses import dataclass, field

TABLE = "table"
END = "end"
SEPARATOR = "|"

type Line = tuple[int, str]


@dataclass(frozen=True)
class Position:
    line: int
    column: int


class TableSyntaxError(Exception):
    message: str
    pos: Position

    def __init__(self, message: str, pos: Position) -> None:
        super().__init__(message)
        self.message = message
        self.pos = pos


@dataclass(frozen=True)
class Entry:
    weight: int
    text: str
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
    pos = Position(line_no, _column(raw))
    name = raw.strip().removeprefix(TABLE).strip()
    if not name:
        raise TableSyntaxError("A table name expected", pos)
    return name, pos


def _entry(raw: str, line_no: int) -> Entry:
    before, sep, after = raw.partition(SEPARATOR)
    if not sep:
        return Entry(1, raw.strip(), Position(line_no, _column(raw)))
    text_pos = Position(line_no, len(raw) - len(after.lstrip()) + 1)
    weight_text = before.strip()
    weight_pos = Position(line_no, _column(raw))
    if not weight_text.isdecimal():
        raise TableSyntaxError("A numeric weight was expected", weight_pos)
    weight = int(weight_text)
    if weight == 0:
        raise TableSyntaxError("A weight must be greater than 0", weight_pos)
    text = after.strip()
    if not text:
        raise TableSyntaxError("A text was expected for the entry", text_pos)
    return Entry(weight=weight, text=text, pos=text_pos)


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
