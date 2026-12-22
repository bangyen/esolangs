"""Exact execution terms for Bifunge playfields from n=2."""

from __future__ import annotations

from esolangs.generation.grid import grid_area
from esolangs.languages.bifunge.generator import _bifunge_chunks


def scaling_cells(n: int, _program: str = "") -> int:
    """Exact worst-case text cell count for Bifunge at arity ``n``."""
    # Exhaustive through n=4, then the lesser shared-tail tree at m = n.
    small = (272, 476, 680, 884, 1224, 1564, 2176, 3808)
    if n < 8:
        return small[n - 1]
    # A chunk program's shape depends only on which inputs matter: AND needs all.
    table = "0" * ((1 << n) - 1) + "1"
    chunks = [
        grid_area(program)
        for m in range(n // 2 - 1, n // 2 + 2)
        if (program := _bifunge_chunks(table, m)) is not None
    ]
    return min([*chunks, *small[n - 1 : n]])
