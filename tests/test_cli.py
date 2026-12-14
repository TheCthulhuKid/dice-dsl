import random
import subprocess
import sys

import click.testing
from click.testing import CliRunner

from dice_dsl.ask.translate import TranslationError
from dice_dsl.cli import ask, confirm_at_terminal, format_error, format_result, roll_command
from dice_dsl.lang.ast import Dice, Select
from dice_dsl.lang.evaluate import DiceRoll, Die, Result
from dice_dsl.lang.parser import parse
from dice_dsl.lang.tokens import DiceSyntaxError


def run(*args: str) -> click.testing.Result:
    return CliRunner().invoke(roll_command, args)


def test_error_shows_a_caret_under_the_problem():
    error = DiceSyntaxError("Expected a number or '('", 4)

    assert format_error("2 * )", error) == "2 * )\n    ^\nExpected a number or '('"


def test_error_at_the_end_puts_the_caret_after_the_expression():
    error = DiceSyntaxError("Expected a closing ')'", 6)

    assert format_error("(1 + 2", error).splitlines()[1] == "      ^"


def test_result_shows_each_die_and_the_total():
    result = Result(total=13, rolls=(DiceRoll(Dice(3, 6), (Die(4), Die(2), Die(5))),))

    assert format_result(result) == "3d6: 4 2 5\nTotal: 13"


def test_dropped_and_exploded_dice_are_marked():
    dice = Dice(2, 6, explode=True, select=Select("dl", 1))
    rolled = (Die(6, exploded=True), Die(1, dropped=True), Die(4))

    result = Result(total=10, rolls=(DiceRoll(dice, rolled),))

    assert format_result(result) == "2d6!dl1: 6! (1) 4\nTotal: 10"


def test_same_seed_gives_the_same_output():
    first = run("10d20", "--seed", "7")
    second = run("10d20", "--seed", "7")

    assert first.exit_code == 0
    assert first.stdout.startswith("10d20: ")
    assert second.stdout == first.stdout


def test_bad_expression_prints_to_stderr_and_exits_with_2():
    result = run("4d6dl1!")

    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr.startswith("4d6dl1!\n      ^\n")


def test_thresholds_option_prints_the_outcome_after_the_total():
    result = run("4 * 3", "--thresholds", "10", "15")

    assert result.exit_code == 0
    assert result.stdout == "Total: 12\nOutcome: partial\n"


def test_thresholds_the_wrong_way_round_exit_with_2():
    assert run("2d6", "--thresholds", "10", "7").exit_code == 2


def test_roll_without_thresholds_prints_no_outcome():
    assert run("4 * 3").stdout == "Total: 12\n"


def test_expression_starting_with_a_minus_needs_no_separator():
    result = run("-1 + 2d6")

    assert result.exit_code == 0
    assert result.stdout.startswith("2d6: ")


class NoDice:
    """A random generator that fails the test when a die is rolled."""

    def randint(self, a: int, b: int) -> int:
        raise AssertionError("a die was rolled")


def no_answer(request: str):
    """A fake translate that has no usable answer."""
    raise TranslationError("no answer")


def test_ask_shows_the_expression_then_rolls_it(capsys):
    shown = []

    def confirm(expression: str) -> bool:
        shown.append(expression)
        return True

    code = ask("four d6, drop the lowest", lambda request: parse("4D6 DL 1"), confirm, random.Random(7))

    assert code == 0
    assert shown == ["4d6dl1"]
    assert capsys.readouterr().out.startswith("4d6dl1: ")


def test_a_request_that_does_not_translate_exits_with_1(capsys):
    assert ask("what is for dinner", no_answer, lambda expression: True, NoDice()) == 1

    printed = capsys.readouterr()
    assert printed.out == ""
    assert printed.err != ""


def test_ask_command_exits_with_1_when_the_request_does_not_translate(monkeypatch):
    monkeypatch.setattr("dice_dsl.cli.load_translate", lambda model: no_answer)

    result = run("what is for dinner", "--ask")

    assert result.exit_code == 1
    assert result.stdout == ""


def test_declining_does_not_roll():
    assert ask("roll a d6", lambda request: parse("1d6"), lambda expression: False, NoDice()) == 0


def test_no_terminal_to_answer_counts_as_declining(monkeypatch):
    def no_terminal(prompt: str) -> str:
        raise EOFError

    monkeypatch.setattr("builtins.input", no_terminal)

    assert confirm_at_terminal("4d6dl1") is False


def test_roll_without_ask_does_not_load_the_framework():
    script = (
        "import sys; from dice_dsl.cli import roll_command; "
        "roll_command(['2d6'], standalone_mode=False); sys.exit('torch' in sys.modules)"
    )

    assert subprocess.run([sys.executable, "-c", script], capture_output=True).returncode == 0
