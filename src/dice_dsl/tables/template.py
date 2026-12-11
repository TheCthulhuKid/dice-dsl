from dataclasses import dataclass, field

from dice_dsl.tables.parser import Position, TableSyntaxError


@dataclass(frozen=True)
class Literal:
    text: str


@dataclass(frozen=True)
class Brace:
    content: str
    pos: Position = field(compare=False, default=Position(1, 1))


type Part = Literal | Brace


def split_template(text: str, start: Position) -> tuple[Part, ...]:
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
