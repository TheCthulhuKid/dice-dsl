from dice_dsl.lang.printer import to_text as dice_to_text
from dice_dsl.tables.parser import END, SEPARATOR, TABLE, Entry, Table
from dice_dsl.tables.template import DicePart, Literal, Part, TableRef


def _part(part: Part) -> str:
    match part:
        case Literal(text):
            return text
        case DicePart(expr):
            return "{" + dice_to_text(expr) + "}"
        case TableRef(name):
            return "{" + name + "}"
        case _:
            raise ValueError("Unknown expression")


def _entry(entry: Entry) -> str:
    return f"  {entry.weight} {SEPARATOR} {''.join(_part(part) for part in entry.parts)}"


def _table(table: Table) -> str:
    entries = "\n".join(_entry(entry) for entry in table.entries)
    return f"{TABLE} {table.name}\n{entries}\n{END}\n"


def to_text(tables: list[Table]) -> str:
    """Return the standard spelling of the tables, which `parse_tables` turns back into the same tables.

    Every entry is printed with its weight, and a blank line separates two tables. The spacing the
    file had is not kept.
    """
    return "\n".join(_table(table) for table in tables)
