from click.testing import CliRunner

from dice_dsl.main import cli
from dice_dsl.tables.cli import table_command

WEATHER = """\
table weather
  in the rain
  in fog that lasts {1d6} hours
  under {2d4} moons
end
"""


def test_dice_dsl_table_prints_a_seeded_roll(tmp_path):
    path = tmp_path / "weather.tbl"
    path.write_text(WEATHER, encoding="utf-8")
    args = [str(path), "weather", "--seed", "7"]

    through_group = CliRunner().invoke(cli, ["table", *args])

    assert through_group.exit_code == 0
    assert len(through_group.stdout.splitlines()) == 1
    assert through_group.stdout == CliRunner().invoke(table_command, args).stdout


def test_help_lists_the_table_command():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert any(line.split()[:1] == ["table"] for line in result.stdout.splitlines())
