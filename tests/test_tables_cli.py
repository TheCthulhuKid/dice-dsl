from pathlib import Path

from click.testing import CliRunner, Result

from dice_dsl.tables.cli import format_error, table_command, table_group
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


def new(path: str, answers: str) -> Result:
    return CliRunner().invoke(table_group, ["new", path], input=answers)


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


def test_new_table_is_written_and_rolls(tmp_path):
    path = write_city(tmp_path)

    added = new(path, "rumour\n{weather} is coming\n2\nthe toll doubles\n\n\n")
    rolled = run(path, "rumour")

    assert added.exit_code == 0
    assert rolled.exit_code == 0
    assert len(rolled.stdout.splitlines()) == 1


def test_broken_file_is_not_touched(tmp_path):
    broken = CITY.replace("{find}", "{fnid}")
    path = write_city(tmp_path, broken)

    result = new(path, "rumour\nrain\n\n\n")

    assert result.exit_code == 2
    assert Path(path).read_text(encoding="utf-8") == broken


def test_new_table_creates_a_missing_file(tmp_path):
    path = str(tmp_path / "fresh.tbl")

    added = new(path, "weather\nrain\n\n\n")

    assert added.exit_code == 0
    assert run(path, "weather").exit_code == 0


def test_file_that_cannot_be_written_is_refused_before_asking(tmp_path):
    result = new(str(tmp_path / "no-such-folder" / "city.tbl"), "weather\nrain\n\n\n")

    assert result.exit_code == 1
    assert result.stdout == ""


def test_list_file_becomes_a_table_that_rolls(tmp_path):
    path = write_city(tmp_path)
    loot = tmp_path / "loot.txt"
    loot.write_text("a purse\n3,a ring\n", encoding="utf-8")

    added = CliRunner().invoke(table_group, ["new", path, "--name", "loot", "--from", str(loot)])
    rolled = run(path, "loot")

    assert added.exit_code == 0
    assert rolled.exit_code == 0
    assert len(rolled.stdout.splitlines()) == 1


def test_from_without_name_is_a_usage_error(tmp_path):
    path = write_city(tmp_path)
    loot = tmp_path / "loot.txt"
    loot.write_text("a purse\n", encoding="utf-8")

    result = CliRunner().invoke(table_group, ["new", path, "--from", str(loot)], input="loot\nrain\n\n\n")

    assert result.exit_code == 2
    assert Path(path).read_text(encoding="utf-8") == CITY


def test_refused_list_shows_the_entry_it_stopped_at(tmp_path):
    path = write_city(tmp_path)
    loot = tmp_path / "loot.txt"
    loot.write_text("a purse\n\n0,a silver ring\n", encoding="utf-8")

    result = CliRunner().invoke(table_group, ["new", path, "--name", "loot", "--from", str(loot)])

    assert result.exit_code == 1
    assert "a silver ring" in result.stderr
    assert Path(path).read_text(encoding="utf-8") == CITY


def test_list_prints_every_table_with_its_entry_count(tmp_path):
    path = write_city(tmp_path)

    result = CliRunner().invoke(table_group, ["list", path])

    assert result.exit_code == 0
    assert result.stdout.splitlines() == ["encounter (2 entries)", "weather (2 entries)", "find (2 entries)"]


def test_list_of_a_broken_file_exits_with_2(tmp_path):
    path = write_city(tmp_path, CITY.replace("{find}", "{fnid}"))

    result = CliRunner().invoke(table_group, ["list", path])

    assert result.exit_code == 2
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
