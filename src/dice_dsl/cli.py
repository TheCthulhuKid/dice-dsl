import argparse
import random
import sys
from collections.abc import Sequence

from dice_dsl.lang.evaluate import Die, Result, evaluate
from dice_dsl.lang.parser import parse
from dice_dsl.lang.printer import to_text
from dice_dsl.lang.thresholds import Outcome, outcome_for
from dice_dsl.lang.tokens import DiceSyntaxError


def format_error(source: str, error: DiceSyntaxError) -> str:
    """Return the expression, a caret under the position of the error, and the message, on three lines."""
    return f"{source}\n{' ' * error.pos}^\n{error.message}"


def _format_die(die: Die) -> str:
    text = f"{die.value}{'!' if die.exploded else ''}"
    if die.dropped:
        text = f"({text})"
    return text


def format_result(result: Result, outcome: Outcome | None = None) -> str:
    """Return one line per dice term, the total, and the outcome when one is given.

    A dropped die is shown as `(2)` and an exploded die as `6!`.
    """
    lines: list[str] = []
    for roll in result.rolls:
        lines.append(f"{to_text(roll.dice)}: {' '.join(_format_die(die) for die in roll.rolled)}")
    lines.append(f"Total: {result.total}")
    if outcome is not None:
        lines.append(f"Outcome: {outcome}")
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(
        prog="roll",
        description="Roll dice written in dice notation, for example '4d6dl1 + 2'.",
        epilog="If the expression starts with '-(', put -- before it: roll -- '-(2d6)'",
    )
    arg_parser.add_argument(
        "expression",
        help="What to roll, in single ('') quotes. NdM rolls N dice with M sides. "
        "Add ! to roll again on a maximum, "
        "and kh, kl, dh or dl with a number to keep or drop the highest or lowest dice. "
        "Use + - * and brackets as usual.",
    )
    arg_parser.add_argument(
        "--thresholds",
        nargs=2,
        type=int,
        metavar=("PARTIAL", "SUCCESS"),
        help="Provide thresholds for success like for PbtA games. "
        "Two whole numbers: the partial threshold and success",
    )
    arg_parser.add_argument(
        "--seed", type=int, help="A whole number that makes the same dice come up every time."
    )
    return arg_parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `roll` command and return its exit code: 0 for a roll, 2 for a mistyped expression.

    Reads the command line when `argv` is None. Bad options exit with 2 through `argparse`.
    """
    arg_parser = _build_parser()
    args = arg_parser.parse_args(argv)
    source = args.expression
    thresholds = args.thresholds
    if thresholds is not None:
        partial, success = thresholds
        if success <= partial:
            arg_parser.error("The success threshold must be higher than the partial")
    try:
        tree = parse(source)
    except DiceSyntaxError as error:
        print(format_error(source, error), file=sys.stderr)
        return 2
    result = evaluate(tree, random.Random(args.seed))
    outcome = None
    if thresholds is not None:
        outcome = outcome_for(result.total, *thresholds)
    print(format_result(result, outcome))
    return 0
