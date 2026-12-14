import random
import sys
from collections.abc import Callable
from pathlib import Path

import click

from dice_dsl.ask.train import DEFAULT_MODEL_PATH
from dice_dsl.ask.translate import Translate, TranslationError, load_translate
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


@click.command("roll", context_settings={"ignore_unknown_options": True})
@click.argument(
    "expression",
    help="What to roll, in single ('') quotes. NdM rolls N dice with M sides. "
    "Add ! to roll again on a maximum, "
    "and kh, kl, dh or dl with a number to keep or drop the highest or lowest dice. "
    "Use + - * and brackets as usual. With --ask: what to roll, in your own words.",
)
@click.option(
    "--ask",
    "in_english",
    is_flag=True,
    help="Read the text as plain English, for example 'roll four d6 and drop the lowest'. "
    "A trained model turns it into notation, which is shown and rolled only after you say yes.",
)
@click.option(
    "--thresholds",
    type=(int, int),
    metavar="PARTIAL SUCCESS",
    help="Provide thresholds for success like for PbtA games. "
    "Two whole numbers: the partial threshold and success",
)
@click.option("--seed", type=int, help="A whole number that makes the same dice come up every time.")
@click.option(
    "--model",
    type=click.Path(path_type=Path),
    default=DEFAULT_MODEL_PATH,
    show_default=True,
    help="With --ask: the file of the trained model.",
)
@click.pass_context
def roll_command(
    ctx: click.Context,
    expression: str,
    in_english: bool,
    thresholds: tuple[int, int] | None,
    seed: int | None,
    model: Path,
) -> None:
    """Roll dice written in dice notation, or with --ask in plain English."""
    rng = random.Random(seed)
    if thresholds is not None:
        partial_success, success = thresholds
        if success <= partial_success:
            raise click.UsageError("The success threshold must be higher than the partial", ctx)
    if in_english:
        translate_request = load_translate(model)
        ctx.exit(ask(expression, translate_request, confirm_at_terminal, rng, thresholds))
    try:
        tree = parse(expression)
    except DiceSyntaxError as error:
        print(format_error(expression, error), file=sys.stderr)
        ctx.exit(2)
    _roll_and_print(tree, rng, thresholds)
