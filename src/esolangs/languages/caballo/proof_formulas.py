"""Source terms of a shared-route program; zero for the tree."""

from esolangs.languages.caballo.shared import shared_bounds


def _shared(n: int, program: str) -> tuple[int, int]:
    """Only the shared route starts by pushing the root's index, ``q2``."""
    return shared_bounds(program, n) if program.startswith("q2") else (0, 0)


def execution_terms(n: int, program: str) -> dict[str, int]:
    """E: a shared program's exact worst steps over every row."""
    return {"E": _shared(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: a shared program's exact peak written bits over every row."""
    return {"W": _shared(n, program)[1]}
