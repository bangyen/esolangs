"""Source terms: a shared route's measured peaks and the strip's depth pushes."""

from esolangs.languages.piet.generator import _push_factored
from esolangs.languages.piet.shared import shared_bounds


def _shared(n: int, program: object) -> tuple[int, int]:
    return shared_bounds(program, n) or (0, 0)


def execution_terms(n: int, program: object) -> dict[str, int]:
    """E: a shared program's exact worst steps over every row."""
    return {"E": _shared(n, program)[0]}


def workspace_terms(n: int, program: object) -> dict[str, int]:
    """W: a shared program's exact peak written bits over every row."""
    return {"W": _shared(n, program)[1]}


def area_terms(n: int, program: object) -> dict[str, int]:
    """F: columns of the pushes of C+2, C and C+1, the outer two factored."""
    del program
    count = -(-(1 << n) // 3)
    sizes = [count]
    for value in (count + 2, count + 1):
        sizes += [operation.size for operation in _push_factored(value)]
    return {"F": sum((size + 1) // 2 for size in sizes)}
