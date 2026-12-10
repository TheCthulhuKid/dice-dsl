from collections.abc import Sequence
from dataclasses import dataclass

from dice_dsl.lang.ast import Expr
from dice_dsl.lang.parser import parse
from dice_dsl.lang.tokens import DiceSyntaxError


@dataclass(frozen=True)
class Score:
    parses: bool
    matches: bool


def score_answer(answer: str, accepted: Sequence[str]) -> Score:
    """Say whether the answer parses, and whether its tree equals one of the accepted trees."""
    try:
        tree = parse(answer)
    except DiceSyntaxError:
        return Score(parses=False, matches=False)
    return score_tree(tree, accepted)


def score_tree(tree: Expr, accepted: Sequence[str]) -> Score:
    """Say whether a tree equals one of the accepted trees."""
    return Score(parses=True, matches=any(tree == parse(acc) for acc in accepted))
