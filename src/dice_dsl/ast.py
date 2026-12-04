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


type Expr = Number | Negate | BinaryOp
