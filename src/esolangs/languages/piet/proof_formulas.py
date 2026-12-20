"""Source terms: a shared route's measured peaks and the pair count's push."""

from esolangs.languages.piet.generator.operations import _columns, _number
from esolangs.languages.piet.shared import shared_bounds
from esolangs.raster import Raster


def _shared(n: int, program: Raster) -> tuple[int, int]:
    return shared_bounds(program, n) or (0, 0)


def execution_terms(n: int, program: Raster) -> dict[str, int]:
    """E: a shared program's worst steps; C: commands that push T/2."""
    return {"E": _shared(n, program)[0], "C": len(_number(1 << (n - 1)))}


def workspace_terms(n: int, program: Raster) -> dict[str, int]:
    """W: a shared program's exact peak written bits; P as in the area."""
    return {"W": _shared(n, program)[1], **area_terms(n, program)}


def area_terms(n: int, program: Raster) -> dict[str, int]:
    """P: columns of the commands that push T/2."""
    del program
    return {"P": _columns(_number(1 << (n - 1)))}
