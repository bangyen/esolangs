"""Source terms: any program's exact worst, its rows run in lockstep."""

from esolangs.languages.caballo.shared import shared_bounds


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: the program's exact worst steps over every row."""
    return {"E": shared_bounds(program, n)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the program's exact peak written bits over every row."""
    return {"W": shared_bounds(program, n)[1]}
