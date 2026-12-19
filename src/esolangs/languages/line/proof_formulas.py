"""Workspace of a default layout run over every row."""

from esolangs.generation.reachable import all_row_bounds
from esolangs.raster import Raster


def workspace_terms(n: int, program: Raster) -> dict[str, int]:
    """W: the most bits at n = 5, where no closed form is attained; else 0."""
    if n != 5:
        return {"W": 0}
    return {"W": all_row_bounds("Line", program, n)[1]}
