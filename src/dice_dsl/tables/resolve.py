from collections.abc import Iterable, Iterator, Mapping, Sequence
from difflib import get_close_matches
from itertools import chain

from dice_dsl.tables.errors import CycleError, TableSyntaxError, UnknownTableError
from dice_dsl.tables.parser import Table
from dice_dsl.tables.template import TableRef


def _refs(table: Table) -> Iterator[TableRef]:
    return (part for entry in table.entries for part in entry.parts if isinstance(part, TableRef))


def _by_name(tables: Sequence[Table]) -> dict[str, Table]:
    lookup: dict[str, Table] = {}
    for table in tables:
        if table.name in lookup:
            raise TableSyntaxError("A table name may only be used once", table.pos)
        lookup[table.name] = table
    return lookup


def _unknown(ref: TableRef, names: Iterable[str]) -> UnknownTableError:
    close = get_close_matches(ref.name, names, n=1)
    suggestion = close[0] if close else None
    return UnknownTableError("Unknown table reference", ref.pos, ref.name, suggestion)


def _visit(name: str, lookup: Mapping[str, Table], path: list[str], finished: set[str]) -> None:
    if name in finished:
        return
    path.append(name)
    for ref in _refs(lookup[name]):
        ref_name = ref.name
        if ref_name in path:
            cycle = path[path.index(ref_name) :]
            cycle.append(ref_name)
            raise CycleError("A table may not lead back to itself", ref.pos, tuple(cycle))
        _visit(ref_name, lookup, path, finished)
    path.pop()
    finished.add(name)


def _check_cycles(lookup: Mapping[str, Table]) -> None:
    path: list[str] = []
    finished: set[str] = set()
    for name in lookup:
        _visit(name, lookup, path, finished)


def resolve(tables: Sequence[Table]) -> dict[str, Table]:
    """Return the tables by name, after checking that every table reference names one of them and
    that no table leads back to itself.

    Run this once after parsing and before any roll: a table may be used before it is defined, so a
    reference can only be checked when the whole file is read. Raises `TableSyntaxError` for a name
    used by two tables, at the second one, and `UnknownTableError` for a reference to a table that
    does not exist, at that reference, with the closest table name as its `suggestion` if there is one.
    Raises `CycleError` for a table that refers to itself, directly or through other tables, at the
    reference that closes the ring, with the ring as its `path`: the table names in order, the first
    one repeated at the end. Every cycle is refused, also one that another entry could leave.
    """
    lookup = _by_name(tables)
    for ref in chain.from_iterable(map(_refs, tables)):
        if ref.name not in lookup:
            raise _unknown(ref, lookup)
    _check_cycles(lookup)
    return lookup
