import random
import sys
from pathlib import Path

import click

from dice_dsl.tables.errors import CycleError, TableSyntaxError, UnknownTableError
from dice_dsl.tables.parser import parse_tables
from dice_dsl.tables.resolve import resolve
from dice_dsl.tables.roll import roll


def _detail(error: TableSyntaxError) -> str | None:
    match error:
        case UnknownTableError(suggestion=str(suggestion)):
            return f"Did you mean '{suggestion}'?"
        case CycleError(path=path):
            return " -> ".join(path)
    return None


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
    detail = _detail(error)
    if detail is not None:
        lines.append(detail)
    return "\n".join(lines)


@click.command("table")
@click.argument("file", type=click.Path(path_type=Path), help="The table file to read.")
@click.argument("table", help="The name of the table in that file to roll on.")
@click.option("--seed", type=int, help="A whole number that makes the same roll come up every time.")
@click.pass_context
def table_command(ctx: click.Context, file: Path, table: str, seed: int | None) -> None:
    """Run the `roll-table` command and return its exit code.

    roll-table [--seed N] FILE TABLE

    0 is a roll, printed as one line. 1 is a file that cannot be read, or a table name that is not
    in the file. 2 is a broken file: nothing is rolled, also when the mistake is in another table
    than the one asked for. Every error goes to stderr. Reads the command line when `argv` is None.
    Bad options exit with 2 through `argparse`.
    """
    try:
        source = file.read_text(encoding="utf-8")
    except OSError as error:
        print(error, file=sys.stderr)
        ctx.exit(1)
    try:
        lookup = resolve(parse_tables(source))
    except TableSyntaxError as error:
        print(format_error(file, source, error), file=sys.stderr)
        ctx.exit(2)
    if table not in lookup:
        print(
            f"The table {table} was not found in the file {file}. Tables: {', '.join(lookup)}",
            file=sys.stderr,
        )
        ctx.exit(1)
    rng = random.Random(seed)
    print(roll(lookup[table], lookup, rng))
