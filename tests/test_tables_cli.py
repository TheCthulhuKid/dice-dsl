from pathlib import Path

from dice_dsl.tables.cli import format_error, main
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


def test_seeded_roll_prints_the_same_line_twice(tmp_path, capsys):
    path = write_city(tmp_path)

    assert main([path, "encounter", "--seed", "7"]) == 0
    first = capsys.readouterr().out
    main([path, "encounter", "--seed", "7"])

    assert len(first.splitlines()) == 1
    assert capsys.readouterr().out == first


def test_rolls_without_a_seed_differ(tmp_path, capsys):
    path = write_city(tmp_path)

    for _ in range(5):
        main([path, "encounter"])

    assert len(set(capsys.readouterr().out.splitlines())) > 1


def test_broken_reference_exits_with_2_and_prints_no_roll(tmp_path, capsys):
    path = write_city(tmp_path, CITY.replace("{find}", "{fnid}"))

    assert main([path, "weather"]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err != ""


def test_missing_file_exits_with_1(tmp_path, capsys):
    assert main([str(tmp_path / "nowhere.tbl"), "encounter"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err != ""


def test_table_name_not_in_the_file_exits_with_1(tmp_path, capsys):
    path = write_city(tmp_path)

    assert main([path, "wether"]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err != ""


def test_error_shows_the_file_position_and_a_caret():
    source = "table street\n  2 | {1d6 +} dogs\nend\n"
    error = TableSyntaxError("Expected a number or '('", Position(line=2, column=13))

    assert format_error(Path("city.tbl"), source, error).splitlines() == [
        "city.tbl:2:13: Expected a number or '('",
        "  2 | {1d6 +} dogs",
        "            ^",
    ]
