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
