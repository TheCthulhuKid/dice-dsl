import itertools
from bisect import bisect_left
from collections.abc import Mapping

from dice_dsl.lang.evaluate import Rng, evaluate
from dice_dsl.tables.parser import Entry, Table
from dice_dsl.tables.template import DicePart, Literal, Part, TableRef


def pick(table: Table, rng: Rng) -> Entry:
    """Return a random entry from a table influenced by its weight."""
    sums = list(itertools.accumulate(entry.weight for entry in table.entries))
    drawn = rng.randint(1, sums[-1])
    idx = bisect_left(sums, drawn)
    return table.entries[idx]


def _text(part: Part, tables: Mapping[str, Table], rng: Rng) -> str:
    match part:
        case Literal(text):
            return text
        case DicePart(expr):
            return str(evaluate(expr, rng).total)
        case TableRef(name):
            return roll(tables[name], tables, rng)


def roll(table: Table, tables: Mapping[str, Table], rng: Rng) -> str:
    """Return the text of one randomly picked entry, with its dice rolled and its table references filled in.

    `tables` holds every table by name, as `resolve` returns it; a reference is replaced by a roll on
    the table it names. The pick is drawn first, then the dice and the references in the order they
    stand in the text, each reference drawing its own pick and dice before the next part.
    """
    picked = pick(table, rng)
    return "".join(_text(part, tables, rng) for part in picked.parts)
