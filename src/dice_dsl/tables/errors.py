from dataclasses import dataclass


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


class UnknownTableError(TableSyntaxError):
    name: str
    suggestion: str | None

    def __init__(self, message: str, pos: Position, name: str, suggestion: str | None = None) -> None:
        super().__init__(message, pos)
        self.name = name
        self.suggestion = suggestion


class CycleError(TableSyntaxError):
    path: tuple[str, ...]

    def __init__(self, message: str, pos: Position, path: tuple[str, ...]) -> None:
        super().__init__(message, pos)
        self.path = path


def detail(error: TableSyntaxError) -> str | None:
    """Return the extra line an error has to offer, or None: the suggested name for an unknown table
    reference, when there is one, and the ring of table names for a cycle.
    """
    match error:
        case UnknownTableError(suggestion=str(suggestion)):
            return f"Did you mean '{suggestion}'?"
        case CycleError(path=path):
            return " -> ".join(path)
    return None
