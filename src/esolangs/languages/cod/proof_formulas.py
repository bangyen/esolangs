"""Resource bounds for the COD generator."""

from functools import cache

from esolangs.languages.cod.generator import _HEIGHT, _code, _layout


def source_terms(_: int, program: str) -> dict[str, int]:
    """C: the program's columns."""
    return {"C": len(program.split("\n", 1)[0])}


def area(n: int, _: str = "") -> int:
    """Cells of the widest program over every table of ``n`` inputs."""
    return _HEIGHT * (worst_table(n)[1] + 7)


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
    if n == 1:
        return max(
            ((t, _node(None, t, -1)) for t in ("00", "01", "10", "11")),
            key=lambda c: c[1],
        )
    keep = n + 2
    return max(
        (
            (a + b, _node(None, a + b, -1) + _join(a, b, keep))
            for a, b in _pairs(n - 1, keep)
        ),
        key=lambda c: c[1],
    )


def _node(code: int | None, table: str, wire: int) -> int:
    """Columns of one node drawing ``table``, its children excluded."""
    height = len(table).bit_length() - 1
    if height == 1:
        return _layout(code, int(table[1]) + 1, int(table[0]) + 1, wire)["width"]
    half = len(table) // 2
    child = _code(height - 1)
    east = child if table[:half] == table[half:] else None
    return _layout(code, child, east, wire)["width"]


def _join(a: str, b: str, keep: int) -> int:
    """Columns of a node's children for halves ``a`` and ``b``."""
    height = len(a).bit_length() - 1
    if a == b:
        return _best(height, keep, wired=True)[a]
    return _best(height, keep, wired=False)[a] + _best(height, keep, wired=True)[b]


def _pairs(height: int, keep: int) -> list[tuple[str, str]]:
    first = sorted(_best(height, keep, wired=False).items(), key=lambda c: -c[1])
    second = sorted(_best(height, keep, wired=True).items(), key=lambda c: -c[1])
    return [(a, b) for a, _ in first for b, _ in second] + [(b, b) for b, _ in second]


@cache
def _best(height: int, keep: int, *, wired: bool) -> dict[str, int]:
    """The ``keep`` widest blocks of ``height``, fed along row 2 or the wire."""
    code = _code(height) if wired else None
    if height == 1:
        return {t: _node(code, t, 2) for t in ("00", "01", "10", "11")}
    width = {
        a + b: _node(code, a + b, 2) + _join(a, b, keep)
        for a, b in _pairs(height - 1, keep)
    }
    return dict(sorted(width.items(), key=lambda c: -c[1])[:keep])
