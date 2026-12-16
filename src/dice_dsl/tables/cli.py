import random
import sys
from collections.abc import Sequence
from pathlib import Path

import click
from click import Command, Context, Group

from dice_dsl.tables.builder import add_table, ask_table
from dice_dsl.tables.errors import TableSyntaxError, detail
from dice_dsl.tables.parser import Table, parse_tables
from dice_dsl.tables.printer import append_table
from dice_dsl.tables.resolve import resolve
from dice_dsl.tables.roll import roll


class RollByDefault(Group):
    """A group that hands its arguments to `roll` when the first one is not one of its commands."""

    def resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]:
        if args[0] not in self.commands:
            args = ["roll", *args]
        return super().resolve_command(ctx, args)


def prompt_at_terminal(question: str) -> str:
    """Ask the question at the terminal and return the answer as typed. An empty answer is allowed."""
    return click.prompt(question, default="", show_default=False)


@click.group("table", cls=RollByDefault)
def table_group() -> None:
    """Roll on a random table from a table file, or add a new table to one.

    Without a command name this rolls: "dice-dsl table FILE TABLE" is the same as
    "dice-dsl table roll FILE TABLE".
    """


def _lookup(ctx: Context, file: Path, source: str) -> dict[str, Table]:
    try:
        return resolve(parse_tables(source))
    except TableSyntaxError as error:
        print(format_error(file, source, error), file=sys.stderr)
        ctx.exit(2)


def _read(ctx: Context, file: Path) -> str:
    try:
        return file.read_text(encoding="utf-8")
    except OSError as error:
        print(error, file=sys.stderr)
        ctx.exit(1)


def _ask(ctx: Context, tables: Sequence[Table]) -> Table:
    try:
        table = ask_table(prompt_at_terminal, tables)
        add_table(tables, table)
    except TableSyntaxError as error:
        print(error.message, file=sys.stderr)
        ctx.exit(1)
    return table


def _write(ctx: Context, source: str, table: Table, file: Path) -> None:
    try:
        file.write_text(append_table(source, table), encoding="utf-8")
    except OSError as error:
        print(error, file=sys.stderr)
        ctx.exit(1)


@table_group.command("new", short_help="Ask for a new table and add it to a table file.")
@click.argument("file", type=click.Path(path_type=Path), help="The table file to add the table to.")
@click.pass_context
def new_command(ctx: Context, file: Path) -> None:
    """Ask for a new table's name, entries and weights, and add the table to a table file.

    The table is added at the end of FILE, and a FILE that does not exist is created. An answer
    that cannot be used is asked again. An empty entry ends the asking.

    Exit codes: 0 is a table added. 1 is a file that cannot be read or written, no entry given,
    or the asking stopped with Ctrl-C. 2 is a broken file: nothing is asked. Only a 0 changes FILE.
    """
    source = _read(ctx, file) if file.exists() else ""
    if not file.parent.is_dir():
        print(f"The folder {file.parent} does not exist, so {file} cannot be created.", file=sys.stderr)
        ctx.exit(1)

    tables = list(_lookup(ctx, file, source).values())
    table = _ask(ctx, tables)
    _write(ctx, source, table, file)
    count = len(table.entries)
    print(f"Added table {table.name} ({count} {'entry' if count == 1 else 'entries'}) to {file}")


def format_error(path: Path, source: str, error: TableSyntaxError) -> str:
    """Return the error as `file:line:column: message`, the line it is on, and a caret under the column.

    An unknown table reference adds a fourth line with the suggested name, when there is one, and a
    cycle adds the ring of table names.
    """
    pos = error.pos
    line = source.splitlines()[pos.line - 1]
    # A tab before the column is repeated, so the caret stays under it however wide a tab is shown.
    indent = "".join("\t" if char == "\t" else " " for char in line[: pos.column - 1])
    lines = [f"{path}:{pos.line}:{pos.column}: {error.message}", line, f"{indent}^"]
    extra = detail(error)
    if extra is not None:
        lines.append(extra)
    return "\n".join(lines)


@click.command("table")
@click.argument("file", type=click.Path(path_type=Path), help="The table file to read.")
@click.argument("table", help="The name of the table in that file to roll on.")
@click.option("--seed", type=int, help="A whole number that makes the same roll come up every time.")
@click.pass_context
def table_command(ctx: click.Context, file: Path, table: str, seed: int | None) -> None:
    """Roll on a random table from a table file.

    Exit codes: 0 is a roll, printed as one line. 1 is a file that cannot be read, or a table
    name that is not in the file. 2 is a broken file: nothing is rolled, also when the mistake
    is in another table than the one asked for. Every error goes to stderr.
    """
    source = _read(ctx, file)
    lookup = _lookup(ctx, file, source)
    if table not in lookup:
        print(
            f"The table {table} was not found in the file {file}. Tables: {', '.join(lookup)}",
            file=sys.stderr,
        )
        ctx.exit(1)
    rng = random.Random(seed)
    print(roll(lookup[table], lookup, rng))


table_group.add_command(table_command, "roll")
