"""Source terms of a shared-route template; zero for the lookup."""

from esolangs.languages.emblema.shared import shared_bounds


def _shared(program: str) -> tuple[int, int]:
    """Only the shared route starts on a level line, ``l0``; the lookup on ``st``."""
    return shared_bounds(program) if program.startswith("l0") else (0, 0)


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """E: a shared template's exact worst steps over every row."""
    return {"E": _shared(program)[0]}


def workspace_terms(_n: int, program: str) -> dict[str, int]:
    """W: a shared template's exact peak written bits over every row."""
    return {"W": _shared(program)[1]}
