"""Tubes source terms: a diagram's step bound from its drawn cells."""

from functools import cache

from esolangs.generation.grid import grid_rank
from esolangs.generation.projection import input_weights
from esolangs.languages.tubes import generator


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
