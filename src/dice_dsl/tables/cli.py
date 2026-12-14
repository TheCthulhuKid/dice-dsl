import argparse
import random
import sys
from collections.abc import Sequence
from pathlib import Path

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


def _build_parser() -> argparse.ArgumentParser:
    arg_parser = argparse.ArgumentParser(
        prog="roll-table",
        description="Roll on a random table from a table file, "
        "for example 'roll-table examples/city.tbl encounter'.",
    )
    arg_parser.add_argument("file", type=Path, help="The table file to read.")
    arg_parser.add_argument("table", help="The name of the table in that file to roll on.")
    arg_parser.add_argument(
        "--seed", type=int, help="A whole number that makes the same roll come up every time."
    )
    return arg_parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the `roll-table` command and return its exit code.

    roll-table [--seed N] FILE TABLE

    0 is a roll, printed as one line. 1 is a file that cannot be read, or a table name that is not
    in the file. 2 is a broken file: nothing is rolled, also when the mistake is in another table
    than the one asked for. Every error goes to stderr. Reads the command line when `argv` is None.
    Bad options exit with 2 through `argparse`.
    """
    arg_parser = _build_parser()
    args = arg_parser.parse_args(argv)
    path = args.file
    table_name = args.table
    try:
        source = path.read_text(encoding="utf-8")
    except OSError as error:
        print(error, file=sys.stderr)
        return 1
    try:
        lookup = resolve(parse_tables(source))
    except TableSyntaxError as error:
        print(format_error(path, source, error), file=sys.stderr)
        return 2
    if table_name not in lookup:
        print(
            f"The table {table_name} was not found in the file {path}. Tables: {', '.join(lookup)}",
            file=sys.stderr,
        )
        return 1
    rng = random.Random(args.seed)
    print(roll(lookup[table_name], lookup, rng))
    return 0
