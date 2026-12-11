from dataclasses import dataclass
from typing import Literal, get_args

type SelectKind = Literal["kh", "kl", "dh", "dl"]
SELECT_KINDS: tuple[SelectKind, ...] = get_args(SelectKind.__value__)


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
    kind: SelectKind
    count: int


type Expr = Number | Negate | BinaryOp | Dice
