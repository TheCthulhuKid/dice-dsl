import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import click
from click.testing import CliRunner

from dice_dsl.cli import roll_command
from dice_dsl.main import LazyGroup, cli
from dice_dsl.tables.cli import table_command

WEATHER = """\
table weather
  in the rain
  in fog that lasts {1d6} hours
  under {2d4} moons
end
"""


TORCH_CHECK = """\
import sys
from dice_dsl.main import cli
cli(sys.argv[1:], standalone_mode=False)
sys.exit("torch" in sys.modules)
"""


def write_weather(tmp_path: Path) -> str:
    path = tmp_path / "weather.tbl"
    path.write_text(WEATHER, encoding="utf-8")
    return str(path)


@click.command("hello")
def hello() -> None:
    print("hello")


def test_dice_dsl_table_prints_a_seeded_roll(tmp_path):
    args = [write_weather(tmp_path), "weather", "--seed", "7"]

    through_group = CliRunner().invoke(cli, ["table", *args])

    assert through_group.exit_code == 0
    assert len(through_group.stdout.splitlines()) == 1
    assert through_group.stdout == CliRunner().invoke(table_command, args).stdout


def test_roll_and_dice_dsl_roll_print_the_same():
    args = ["4d6dl1 + 2", "--seed", "7"]

    short_name = CliRunner().invoke(roll_command, args)
    through_group = CliRunner().invoke(cli, ["roll", *args])

    assert short_name.exit_code == 0
    assert short_name.stdout.startswith("4d6dl1: ")
    assert through_group.stdout == short_name.stdout


def test_help_lists_the_table_command():
    result = CliRunner().invoke(cli, ["--help"])

    assert result.exit_code == 0
    assert any(line.split()[:1] == ["table"] for line in result.stdout.splitlines())


def test_a_command_is_not_imported_until_it_is_asked_for(monkeypatch):
    monkeypatch.setitem(sys.modules, "fake_commands", SimpleNamespace(hello=hello))
    group = LazyGroup(lazy_subcommands={"hello": "fake_commands:hello", "broken": "no_such_module:broken"})

    result = CliRunner().invoke(group, ["hello"])

    assert result.exit_code == 0
    assert result.stdout == "hello\n"


def test_table_command_does_not_import_torch(tmp_path):
    # A fresh interpreter, because other tests have already imported torch into this one.
    command = [sys.executable, "-c", TORCH_CHECK, "table", write_weather(tmp_path), "weather"]

    finished = subprocess.run(command, capture_output=True, text=True)

    assert len(finished.stdout.splitlines()) == 1
    assert finished.returncode == 0
