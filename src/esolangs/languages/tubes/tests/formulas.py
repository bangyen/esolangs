"""Tubes source terms: a diagram's step bound from its drawn cells."""

from functools import cache

from esolangs.generation.grid import grid_rank
from esolangs.generation.projection import input_weights
from esolangs.languages.tubes import generator


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: a program's longest run, a bound on a diagram only.

    A row lookup enters its first row, w + 5 cells a gadget of weight w on a
    0, one a bare read, and seven between.  A plane's snake, return columns,
    band and climb are each entered once, and a 1 takes the longer arm of
    each gadget: every cell but the straight arms and the start.  A diagram path only
    steps east, north or south, but for one west step onto a fresh cell under
    each three-child bus, so it never enters a cell twice.
    """
    rows = program.split("\n")
    drawn = sum(ch not in " \n" for ch in program)
    if "╜" in program:
        # A paired plane's decoder draws 35 cells right of the climb and
        # enters at most 16: the last input 0 on a cell of 1.
        skipped = 19 if "╡" in program else 0
        return {"K": drawn - _straight_cells(rows) - 1 - skipped}
    if "◇" in next(row for row in rows if "▶" in row):
        return {"K": drawn}
    gadgets = rows[1].count("╤")
    weights = gadgets + rows[1].count("═")
    reads = rows[1].count("◇") - gadgets
    return {"K": len(rows[0].strip()) + weights + 5 * gadgets + reads + 6}


def _straight_cells(rows: list[str]) -> int:
    """A plane's gadget cells between ``╢`` and ``┤`` or ``╧`` and ``┴``."""
    cells = 0
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == "╢":
                cells += next(i for i in range(len(rows)) if rows[y + 1 + i][x] == "┤")
            elif ch == "╧":
                cells += row.index("┴", x) - x - 1
    return cells


#: Exhaustive or two-zero maxima below the planes (see language.toml).
_SMALL_WORKSPACE = {1: 13, 2: 33, 3: 62, 4: 120, 5: 242}


@cache
def plane_width(n: int) -> int:
    """The width C of the smallest plane, one row a cell, with three zeros."""
    size = 1 << n
    table = "".join(
        "0" if i in (size - 1, size - 6, size - 11) else "1" for i in range(size)
    )
    lookup = input_weights(table, n)
    planes = ((generator._plane(lookup, 1 << k), 1 << k) for k in range(1, n))
    return min((grid_rank(plane), cols) for plane, cols in planes if plane)[1]


def workspace_attainer(n: int) -> str:
    """The cheapest zeros (in plane cell bits) that still ship plane C.

    Plane cell (x, y) costs max(1, bl x) + max(1, bl y) + 1, entry i sitting
    at x + Cy = T-1-i.  At n=6 two cost-3 zeros, at n=7 cells (1,1) and
    (0,3); from n=8 (1,1), (3,0), (0,3): eleven bits.  No table with fewer
    zeros ships a plane from n=8 (all 32,896 at n=8; the diagram's area is
    O(n) against the plane's 2T), and every other three-zero set costs at
    least 12 (notes/easy-exact/tubes_removal.py).
    """
    size, cols = 1 << n, plane_width(n)
    spots = {6: (1, cols), 7: (cols + 1, 3 * cols)}.get(n, (cols + 1, 3, 3 * cols))
    return "".join("0" if size - 1 - i in spots else "1" for i in range(size))


def workspace(n: int, _: str = "") -> int:
    """Worst bits: the full plane less the cheapest zeros, plus E.

    A plane with R rows of C columns writes (n-1)T + 2(R+C) bits of one
    cells; the reads add the scratch ((C-2, 2R-1), 2), n+3 bits, a memory
    pointer of n+1, heading 2, the code pointer bl(width-1)+bl(height-1)
    and cursor bl(2n-1).  Other widths need a zero in each of their rows.
    """
    return _workspace(n)


@cache
def _workspace(n: int) -> int:
    if n in _SMALL_WORKSPACE:
        return _SMALL_WORKSPACE[n]
    size, cols = 1 << n, plane_width(n)
    removed = {6: 6, 7: 7}.get(n, 11)
    drawing = generator._plane(input_weights(workspace_attainer(n), n), cols)
    assert drawing is not None
    lines = drawing.split("\n")
    pointer = (max(map(len, lines)) - 1).bit_length() + (len(lines) - 1).bit_length()
    plane = (n - 1) * size + 2 * (size // cols + cols) - removed
    return plane + pointer + 2 * n + 6 + (2 * n - 1).bit_length()
