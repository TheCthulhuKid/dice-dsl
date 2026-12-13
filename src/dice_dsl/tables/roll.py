import itertools
from bisect import bisect_left

from dice_dsl.lang.evaluate import Rng, evaluate
from dice_dsl.tables.parser import Entry, Table
from dice_dsl.tables.template import Literal, Part


def pick(table: Table, rng: Rng) -> Entry:
    """Return a random entry from a table influenced by its weight."""
    sums = list(itertools.accumulate(entry.weight for entry in table.entries))
    drawn = rng.randint(1, sums[-1])
    idx = bisect_left(sums, drawn)
    return table.entries[idx]


def _text(part: Part, rng: Rng) -> str:
    return part.text if isinstance(part, Literal) else str(evaluate(part.expr, rng).total)


def roll(table: Table, rng: Rng) -> str:
    """Return the text of one randomly picked entry, with each of its dice rolled and filled in.

    The pick is drawn first, then the dice in the order they stand in the text.
    """
    picked = pick(table, rng)
    return "".join(_text(part, rng) for part in picked.parts)
