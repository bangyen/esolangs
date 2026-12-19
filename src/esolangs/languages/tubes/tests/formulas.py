"""Tubes source terms: a diagram's step bound from its drawn cells."""

from functools import cache

from esolangs.generation.projection import input_weights
from esolangs.languages.tubes import generator


def execution_terms(_: int, program: str) -> dict[str, int]:
    """K: a diagram's or a plane's drawn cells, or 0 for a row lookup.

    A diagram path only steps east, north or south, but for one west step
    onto a fresh cell under each three-child bus, so it never enters a cell
    twice.  A plane's snake, return columns, gadget arms, band and climb are
    each entered once.  The diagram reads input 0 on its start row; a plane
    climbs through its ``╜``.  The row lookup does neither.
    """
    start = next(row for row in program.split("\n") if "▶" in row)
    if "◇" not in start and "╜" not in program:
        return {"K": 0}
    return {"K": sum(ch not in " \n" for ch in program)}


#: Exhaustive or two-zero maxima below the planes (see language.toml).
_SMALL_WORKSPACE = {1: 13, 2: 33, 3: 62, 4: 120, 5: 242}


@cache
def plane_width(n: int) -> int:
    """The plane width C the generator gives a table with three zeros."""
    size = 1 << n
    table = "".join(
        "0" if i in (size - 1, size - 6, size - 11) else "1" for i in range(size)
    )
    lookup = input_weights(table, n)
    program = generator.tubes(table)
    return next(
        1 << k for k in range(1, n) if program == generator._plane(lookup, 1 << k)
    )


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
    lines = generator.tubes(workspace_attainer(n)).split("\n")
    pointer = (max(map(len, lines)) - 1).bit_length() + (len(lines) - 1).bit_length()
    plane = (n - 1) * size + 2 * (size // cols + cols) - removed
    return plane + pointer + 2 * n + 6 + (2 * n - 1).bit_length()
