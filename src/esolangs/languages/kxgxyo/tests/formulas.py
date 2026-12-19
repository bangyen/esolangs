"""Source terms of a shared-route program; zero for a tree."""

from esolangs.languages.kxgxyo.generator import _tree
from esolangs.languages.kxgxyo.shared import shared_bounds


def route_sizes(table: str) -> dict[str, int]:
    """The tree route's length; the shipped program is never longer."""
    return {"tree": len(_tree(table))}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: the shared program's exact worst steps to its first exact repeat."""
    bounds = shared_bounds(program, n)
    return {"K": bounds[0] if bounds else 0}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: its peak stack bits, the spin's index and the input cursor."""
    bounds = shared_bounds(program, n)
    if bounds is None:
        return {"W": 0}
    spin = len(program.split()) - program.split().count("k") - 1
    return {"W": bounds[1] + spin.bit_length() + n.bit_length()}
