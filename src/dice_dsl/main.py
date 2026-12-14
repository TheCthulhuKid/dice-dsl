import click

from dice_dsl.tables.cli import table_command


@click.group()
def cli() -> None:
    """Dice-rolling tools. Each command below has a --help of its own."""


cli.add_command(table_command)
