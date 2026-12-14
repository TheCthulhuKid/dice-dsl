import importlib
from typing import Any

import click
from click import Command, Context, Group


class LazyGroup(Group):
    """A group that imports a subcommand only when it is asked for."""

    def __init__(self, *args: Any, lazy_subcommands: dict[str, str] | None = None, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.lazy_subcommands = lazy_subcommands or {}

    def list_commands(self, ctx: Context) -> list[str]:
        return sorted([*self.lazy_subcommands, *super().list_commands(ctx)])

    def get_command(self, ctx: Context, cmd_name: str) -> Command | None:
        if cmd_name not in self.lazy_subcommands:
            return super().get_command(ctx, cmd_name)
        module_path, _, command = self.lazy_subcommands[cmd_name].partition(":")
        module = importlib.import_module(module_path)
        return getattr(module, command)


LAZY_SUBCOMMANDS = {
    "table": "dice_dsl.tables.cli:table_command",
    "roll": "dice_dsl.cli:roll_command",
}


@click.group(cls=LazyGroup, lazy_subcommands=LAZY_SUBCOMMANDS)
def cli() -> None:
    """Dice-rolling tools. Each command below has a --help of its own."""


if __name__ == "__main__":
    cli()
