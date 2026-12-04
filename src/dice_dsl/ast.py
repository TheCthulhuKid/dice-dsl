from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Number:
    value: int


@dataclass(frozen=True)
class Negate:
    operand: Expr


@dataclass(frozen=True)
class BinaryOp:
    op: Literal["+", "-", "*"]
    left: Expr
    right: Expr


@dataclass(frozen=True)
class Dice:
    count: int
    sides: int
    explode: bool = False
    select: Select | None = None


@dataclass(frozen=True)
class Select:
    kind: Literal["kh", "kl", "dh", "dl"]
    count: int


type Expr = Number | Negate | BinaryOp | Dice
