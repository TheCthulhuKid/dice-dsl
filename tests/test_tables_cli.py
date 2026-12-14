from pathlib import Path

from click.testing import CliRunner, Result

from dice_dsl.tables.cli import format_error, table_command
from dice_dsl.tables.errors import Position, TableSyntaxError

CITY = """\
table encounter
  2 | {10d20} rats, {weather}
  1 | {weather}, and a {find} worth {10d20} coins
end

table weather
  2 | in the rain
  1 | in fog that lasts {1d6} hours
end

table find
  purse
  ring
end
"""


def write_city(tmp_path: Path, source: str = CITY) -> str:
    path = tmp_path / "city.tbl"
    path.write_text(source, encoding="utf-8")
    return str(path)


def run(*args: str) -> Result:
    return CliRunner().invoke(table_command, args)


def test_seeded_roll_prints_the_same_line_twice(tmp_path):
    path = write_city(tmp_path)

    first = run(path, "encounter", "--seed", "7")
    second = run(path, "encounter", "--seed", "7")

    assert first.exit_code == 0
    assert len(first.stdout.splitlines()) == 1
    assert second.stdout == first.stdout


def test_rolls_without_a_seed_differ(tmp_path):
    path = write_city(tmp_path)

    rolls = {run(path, "encounter").stdout for _ in range(5)}

    assert len(rolls) > 1


def test_broken_reference_exits_with_2_and_prints_no_roll(tmp_path):
    path = write_city(tmp_path, CITY.replace("{find}", "{fnid}"))

    result = run(path, "weather")

    assert result.exit_code == 2
    assert result.stdout == ""
    assert result.stderr != ""


def test_missing_file_exits_with_1(tmp_path):
    result = run(str(tmp_path / "nowhere.tbl"), "encounter")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr != ""


def test_table_name_not_in_the_file_exits_with_1(tmp_path):
    path = write_city(tmp_path)

    result = run(path, "wether")

    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr != ""


def test_error_shows_the_file_position_and_a_caret():
    source = "table street\n  2 | {1d6 +} dogs\nend\n"
    error = TableSyntaxError("Expected a number or '('", Position(line=2, column=13))

    assert format_error(Path("city.tbl"), source, error).splitlines() == [
        "city.tbl:2:13: Expected a number or '('",
        "  2 | {1d6 +} dogs",
        "            ^",
    ]
