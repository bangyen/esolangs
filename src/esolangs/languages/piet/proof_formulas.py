"""Source terms of a shared-route program; zero for the other layouts."""

from esolangs.languages.piet.shared import shared_bounds


def _shared(n: int, program: object) -> tuple[int, int]:
    return shared_bounds(program, n) or (0, 0)


def execution_terms(n: int, program: object) -> dict[str, int]:
    """E: a shared program's exact worst steps over every row."""
    return {"E": _shared(n, program)[0]}


def workspace_terms(n: int, program: object) -> dict[str, int]:
    """W: a shared program's exact peak written bits over every row."""
    return {"W": _shared(n, program)[1]}
