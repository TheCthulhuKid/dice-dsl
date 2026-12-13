from dataclasses import dataclass, field

from dice_dsl.lang.ast import Expr
from dice_dsl.lang.parser import parse
from dice_dsl.lang.tokens import DiceSyntaxError
from dice_dsl.tables.errors import Position, TableSyntaxError


@dataclass(frozen=True)
class Literal:
    text: str


@dataclass(frozen=True)
class Brace:
    content: str
    pos: Position = field(compare=False, default=Position(1, 1))


@dataclass(frozen=True)
class DicePart:
    expr: Expr


type Part = Literal | DicePart


def split_template(text: str, start: Position) -> tuple[Literal | Brace, ...]:
    """Return the text cut into its literal parts and its `{...}` parts, in order.

    `start` is where the text begins in the table file, so every position is a position in that file.
    A brace's position is where its content starts. Raises `TableSyntaxError` for a `{` that is never
    closed, at that `{`, and for a `}` with no `{` before it, at that `}`.
    """

    def at(index: int) -> Position:
        return Position(start.line, start.column + index)

    parts = []
    idx = 0
    while idx < len(text):
        opening = text.find("{", idx)
        literal_end = opening if opening != -1 else len(text)
        literal = text[idx:literal_end]
        if "}" in literal:
            raise TableSyntaxError("Unexpected closing '}' found", at(text.find("}", idx)))
        if literal:
            parts.append(Literal(literal))
        if opening == -1:
            break

        closing = text.find("}", opening + 1)
        content = text[opening + 1 : closing]
        if closing == -1 or "{" in content:
            raise TableSyntaxError("A closing '}' was expected", at(opening))

        parts.append(Brace(content, at(opening + 1)))
        idx = closing + 1
    return tuple(parts)


def _dice_brace(brace: Brace) -> DicePart:
    try:
        return DicePart(parse(brace.content))
    except DiceSyntaxError as error:
        pos = Position(brace.pos.line, brace.pos.column + error.pos)
        raise TableSyntaxError(error.message, pos) from error


def parse_template(text: str, start: Position) -> tuple[Part, ...]:
    """Return the parts of an entry's text, with the content of every brace parsed as dice.

    `start` is where the text begins in the table file. Raises `TableSyntaxError` for a broken brace,
    and for dice that do not parse, at the position the mistake has in that file.
    """
    parts = split_template(text, start)
    return tuple(part if isinstance(part, Literal) else _dice_brace(part) for part in parts)
