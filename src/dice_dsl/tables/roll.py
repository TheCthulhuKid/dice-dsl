import itertools
from bisect import bisect_left

from dice_dsl.lang.evaluate import Rng
from dice_dsl.tables.parser import Entry, Table


def pick(table: Table, rng: Rng) -> Entry:
    """Return a random entry from a table influenced by its weight."""
    sums = list(itertools.accumulate(entry.weight for entry in table.entries))
    drawn = rng.randint(1, sums[-1])
    idx = bisect_left(sums, drawn)
    return table.entries[idx]
