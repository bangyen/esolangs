"""Resource bounds for the COD generator."""

from functools import cache

from esolangs.generation.reachable import all_row_bounds
from esolangs.languages.cod.generator import (
    _HEIGHT,
    _code,
    _constant_layout,
    _Feed,
    _layout,
)


def source_terms(_: int, program: str) -> dict[str, int]:
    """C: the program's columns."""
    return {"C": len(program.split("\n", 1)[0])}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the bits of the live cods and the cursor, over every row."""
    return {"W": all_row_bounds("COD", program, n)[1]}


def area(n: int, _: str = "") -> int:
    """Cells of the widest program over every table of ``n`` inputs."""
    return _HEIGHT * (worst_table(n)[1] + 3)


def worst_table(n: int) -> tuple[str, int]:
    """Return a table whose tree is widest, and its root block's columns.

    A block's width depends only on its subtable and on how it is fed: along
    row 2 (a first child) or from the wire (code ``h + 2``).  A node's halves
    A, B add their blocks, A fed along row 2 and B from the wire, unless
    A == B, when one of them follows a bare read.  The j widest blocks of a
    height come from pairs among the j + 1 widest of each kind below (a
    better first half than A is only lost when it equals B), so keeping
    n + 2 of each kind is exact.
    """
    return next(iter(_best(n, n + 2, "start").items()))


@cache
def _block(feed: _Feed, table: str) -> int:
    """Columns of the block drawing ``table``, its children included."""
    height = len(table).bit_length() - 1
    if table in ("0" * len(table), "1" * len(table)):
        return _constant_layout(height, feed, int(table[0]) + 1).width
    half, ignored = len(table) // 2, 0
    while table[:half] == table[half:]:
        table, half, ignored = table[:half], half // 2, ignored + 1
    if half == 1:
        south, east = int(table[1]) + 1, int(table[0]) + 1
        return _layout(height, feed, south, east, ignored).width
    child = _code(height - ignored - 1)
    node = _layout(height, feed, child, None, ignored).width
    return node + _block("row", table[:half]) + _block("wire", table[half:])


@cache
def _best(height: int, keep: int, feed: _Feed) -> dict[str, int]:
    """The ``keep`` widest blocks of ``height`` fed by ``feed``, widest first."""
    if height == 1:
        tables = ["00", "01", "10", "11"]
    else:
        first = _best(height - 1, keep, "row")
        second = _best(height - 1, keep, "wire")
        tables = [a + b for a in first for b in second]
        tables += [b + b for b in second]
    width = {table: _block(feed, table) for table in tables}
    return dict(sorted(width.items(), key=lambda c: -c[1])[:keep])
