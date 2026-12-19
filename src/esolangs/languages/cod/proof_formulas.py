"""Resource bounds for the COD generator."""

from functools import cache

from esolangs.languages.cod.generator import _HEIGHT, _code, _Feed, _layout


def source_terms(_: int, program: str) -> dict[str, int]:
    """C: the program's columns."""
    return {"C": len(program.split("\n", 1)[0])}


def area(n: int, _: str = "") -> int:
    """Cells of the widest program over every table of ``n`` inputs."""
    return _HEIGHT * (worst_table(n)[1] + 3)


def worst_table(n: int) -> tuple[str, int]:
    """Return a table whose tree is widest, and its root block's columns.

    A block's width depends only on its subtable and on how it is fed: along
    row 2 (a first child) or from the wire (code ``h + 2``).  A node's halves
    A, B add their blocks, A fed along row 2 and B from the wire, unless
    A == B, when only B's wire-fed block follows.  The j widest blocks of a
    height come from pairs among the j + 1 widest of each kind below (a
    better first half than A is only lost when it equals B), so keeping
    n + 2 of each kind is exact.
    """
    return next(iter(_best(n, n + 2, "start").items()))


def _node(feed: _Feed, table: str) -> int:
    """Columns of one node drawing ``table``, its children excluded."""
    height = len(table).bit_length() - 1
    if height == 1:
        return _layout(1, feed, int(table[1]) + 1, int(table[0]) + 1).width
    half = len(table) // 2
    child = _code(height - 1)
    east = child if table[:half] == table[half:] else None
    return _layout(height, feed, child, east).width


def _join(a: str, b: str, keep: int) -> int:
    """Columns of a node's children for halves ``a`` and ``b``."""
    height = len(a).bit_length() - 1
    second = _best(height, keep, "wire")[b]
    return second if a == b else _best(height, keep, "row")[a] + second


def _pairs(height: int, keep: int) -> list[tuple[str, str]]:
    first, second = _best(height, keep, "row"), _best(height, keep, "wire")
    return [(a, b) for a in first for b in second] + [(b, b) for b in second]


@cache
def _best(height: int, keep: int, feed: _Feed) -> dict[str, int]:
    """The ``keep`` widest blocks of ``height`` fed by ``feed``, widest first."""
    if height == 1:
        width = {t: _node(feed, t) for t in ("00", "01", "10", "11")}
    else:
        width = {
            a + b: _node(feed, a + b) + _join(a, b, keep)
            for a, b in _pairs(height - 1, keep)
        }
    return dict(sorted(width.items(), key=lambda c: -c[1])[:keep])
