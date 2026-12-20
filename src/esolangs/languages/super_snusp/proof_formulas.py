"""Workspace of a flat lookup, its table one literal or folded into several."""

from esolangs.generation.reachable import all_row_bounds


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: a folded program's bits over every row; 0 for one literal."""
    if "{<[" not in program:
        return {"W": 0}
    return {"W": all_row_bounds("Super SNUSP", program, n)[1]}
