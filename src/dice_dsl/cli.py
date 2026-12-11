import argparse
import random
import sys
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path

from dice_dsl.ask.train import DEFAULT_MODEL_PATH, load_model, pick_device
from dice_dsl.ask.translate import Translate, TranslationError, greedy, translate
from dice_dsl.lang.ast import Expr
from dice_dsl.lang.evaluate import Die, Result, Rng, evaluate
from dice_dsl.lang.parser import parse
from dice_dsl.lang.printer import to_text
from dice_dsl.lang.thresholds import Outcome, outcome_for
from dice_dsl.lang.tokens import DiceSyntaxError

type Confirm = Callable[[str], bool]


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


def _roll_and_print(tree: Expr, rng: Rng, thresholds: tuple[int, int] | None = None) -> None:
    result = evaluate(tree, rng)
    outcome = None
    if thresholds is not None:
        outcome = outcome_for(result.total, *thresholds)
    print(format_result(result, outcome))


def ask(
    request: str, translate: Translate, confirm: Confirm, rng: Rng, thresholds: tuple[int, int] | None = None
) -> int:
    """Translate the request, show its expression to `confirm`, and roll it only on a yes.

    Return the exit code: 0 for a roll or a no, 1 when the request does not translate. The reason
    for a 1 goes to stderr, and nothing is rolled.
    """
    try:
        tree = translate(request)
    except TranslationError as error:
        print(error, file=sys.stderr)
        return 1
    if not confirm(to_text(tree)):
        print("Not rolled")
        return 0
    _roll_and_print(tree, rng, thresholds)
    return 0


def confirm_at_terminal(expression: str) -> bool:
    """Ask at the terminal whether to roll the expression. Only `y` or `yes` is a yes.

    No terminal to answer counts as a no.
    """
    try:
        answer = input(f"Roll {expression}? [y/N] ")
    except EOFError:
        return False
    return answer.strip().lower() in ("y", "yes")


def _build_parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(
        prog="roll",
        description="Roll dice written in dice notation, for example '4d6dl1 + 2', "
        "or with --ask in plain English.",
        epilog="If the expression starts with '-(', put -- before it: roll -- '-(2d6)'",
    )
    arg_parser.add_argument(
        "--ask",
        action="store_true",
        help="Read the text as plain English, for example 'roll four d6 and drop the lowest'. "
        "A trained model turns it into notation, which is shown and rolled only after you say yes.",
    )
    arg_parser.add_argument(
        "expression",
        help="What to roll, in single ('') quotes. NdM rolls N dice with M sides. "
        "Add ! to roll again on a maximum, "
        "and kh, kl, dh or dl with a number to keep or drop the highest or lowest dice. "
        "Use + - * and brackets as usual. With --ask: what to roll, in your own words.",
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
    arg_parser.add_argument(
        "--model",
        type=Path,
        default=DEFAULT_MODEL_PATH,
        help=f"With --ask: the file of the trained model. Default is '{DEFAULT_MODEL_PATH}'",
    )
    return arg_parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `roll` command and return its exit code.

    roll [--ask] [--model FILE] [--thresholds P S] [--seed N] TEXT

    0 is a roll, or with `--ask` a no to the question. 1 is a request that does not translate.
    2 is a mistyped expression. Reads the command line when `argv` is None. Bad options exit with 2
    through `argparse`.
    """
    arg_parser = _build_parser()
    args = arg_parser.parse_args(argv)
    rng = random.Random(args.seed)
    source = args.expression
    thresholds = args.thresholds
    if thresholds is not None:
        partial_success, success = thresholds
        if success <= partial_success:
            arg_parser.error("The success threshold must be higher than the partial")
    if args.ask:
        model = load_model(args.model.expanduser(), pick_device())
        translate_request = partial(translate, next_id=greedy(model))
        return ask(source, translate_request, confirm_at_terminal, rng, thresholds)
    try:
        tree = parse(source)
    except DiceSyntaxError as error:
        print(format_error(source, error), file=sys.stderr)
        return 2
    _roll_and_print(tree, rng, thresholds)
    return 0
