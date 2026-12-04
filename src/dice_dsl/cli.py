import argparse
import random
import sys
from collections.abc import Sequence

from dice_dsl.evaluate import Die, Result, evaluate
from dice_dsl.parser import parse
from dice_dsl.tokens import DiceSyntaxError


def format_error(source: str, error: DiceSyntaxError) -> str:
    return f"{source}\n{' ' * error.pos}^\n{error.message}"


def _format_die(die: Die) -> str:
    val = f"{die.value}{'!' if die.exploded else ''}"
    if die.dropped:
        val = f"({val})"
    return val


def format_result(result: Result) -> str:
    lines = []
    for roll in result.rolls:
        lines.append(
            f"{roll.dice.count}d{roll.dice.sides}: {' '.join(_format_die(die) for die in roll.rolled)}"
        )
    lines.append(f"Total: {result.total}")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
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
        "--seed", type=int, required=False, help="A whole number that makes the same dice come up every time."
    )
    args = arg_parser.parse_args(argv)
    source = args.expression
    try:
        tree = parse(source)
    except DiceSyntaxError as error:
        print(format_error(source, error), file=sys.stderr)
        return 2

    result = evaluate(tree, random.Random(args.seed))
    print(format_result(result))
    return 0
