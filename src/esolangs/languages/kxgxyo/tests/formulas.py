"""Source terms of a shared-route program; zero for a tree."""

from esolangs.languages.kxgxyo.shared import stack_bounds


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: a shared or lookup program's exact worst steps to its first repeat."""
    bounds = stack_bounds(program, n)
    return {"K": bounds[0] if bounds else 0}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: its peak stack bits and highest index on a row, and the input cursor."""
    bounds = stack_bounds(program, n)
    return {"W": bounds[1] + n.bit_length() if bounds else 0}
