import pytest

from dice_dsl.cli import format_error, format_result, main
from dice_dsl.lang.ast import Dice, Select
from dice_dsl.lang.evaluate import DiceRoll, Die, Result
from dice_dsl.lang.tokens import DiceSyntaxError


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


def test_same_seed_gives_the_same_output(capsys):
    assert main(["10d20", "--seed", "7"]) == 0
    first = capsys.readouterr().out

    main(["10d20", "--seed", "7"])

    assert first.startswith("10d20: ")
    assert capsys.readouterr().out == first


def test_bad_expression_prints_to_stderr_and_exits_with_2(capsys):
    assert main(["4d6dl1!"]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("4d6dl1!\n      ^\n")


def test_thresholds_option_prints_the_outcome_after_the_total(capsys):
    assert main(["4 * 3", "--thresholds", "10", "15"]) == 0

    assert capsys.readouterr().out == "Total: 12\nOutcome: partial\n"


def test_thresholds_the_wrong_way_round_exit_with_2():
    with pytest.raises(SystemExit) as excinfo:
        main(["2d6", "--thresholds", "10", "7"])

    assert excinfo.value.code == 2


def test_roll_without_thresholds_prints_no_outcome(capsys):
    main(["4 * 3"])

    assert capsys.readouterr().out == "Total: 12\n"
