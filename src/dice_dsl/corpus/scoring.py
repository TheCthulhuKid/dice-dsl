from collections.abc import Sequence
from dataclasses import dataclass

from dice_dsl.lang.ast import Expr
from dice_dsl.lang.parser import parse


@dataclass(frozen=True)
class Score:
    parses: bool
    matches: bool


def score_tree(tree: Expr, accepted: Sequence[str]) -> Score:
    """Say whether a tree equals one of the accepted trees."""
    return Score(parses=True, matches=any(tree == parse(acc) for acc in accepted))
