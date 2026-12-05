"""Source terms of a shared-route program; zero for the lookup."""

from esolangs.languages.unsquare.shared import shared_bounds


def _shared(program: str) -> tuple[int, int]:
    """Only the shared route prints right after a loop, ``<o``."""
    return shared_bounds(program) if program.endswith("<o") else (0, 0)


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """E: a shared program's exact worst commands over every row."""
    return {"E": _shared(program)[0]}


def workspace_terms(_n: int, program: str) -> dict[str, int]:
    """W: a shared program's exact peak written bits over every row."""
    return {"W": _shared(program)[1]}
