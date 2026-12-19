"""Source terms: a shared route's measured peaks and the strip's depth pushes."""

from esolangs.generation.reachable import row_bounds
from esolangs.languages.piet.generator import _push_factored
from esolangs.languages.piet.shared import shared_bounds
from esolangs.raster import Raster


def _shared(n: int, program: Raster) -> tuple[int, int]:
    return shared_bounds(program, n) or (0, 0)


def execution_terms(n: int, program: Raster) -> dict[str, int]:
    """E: a shared program's worst steps over every row, or any other's on one.

    Outside the shared route every row crosses the same blocks: an input
    only turns the fixed lane's direction (docs/proofs/piet-steps.md).
    """
    steps = _shared(n, program)[0]
    return {"E": steps or row_bounds("Piet", program, ((0,) * n, (1,) * n))[0]}


def workspace_terms(n: int, program: Raster) -> dict[str, int]:
    """W: a shared program's exact peak written bits over every row."""
    return {"W": _shared(n, program)[1]}


def area_terms(n: int, program: Raster) -> dict[str, int]:
    """F: columns of the pushes of C+2, C and C+1, the outer two factored."""
    del program
    count = -(-(1 << n) // 3)
    sizes = [count]
    for value in (count + 2, count + 1):
        sizes += [operation.size for operation in _push_factored(value)]
    return {"F": sum((size + 1) // 2 for size in sizes)}
