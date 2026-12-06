"""Source terms of a shared-route template; zero for the tree."""

from esolangs.languages.retrograde.shared import shared_bounds


def _shared(program: str) -> tuple[int, int]:
    """Only the shared route spaces its inputs ``k + 1 >= 2`` cells apart.

    The tree's first slot is followed by one ``>``; at one input the shared
    route is never shorter (14 chars against at most 9).
    """
    return shared_bounds(program) if program[1:3] == ">>" else (0, 0)


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """E: a shared template's exact worst commands over every row."""
    return {"E": _shared(program)[0]}


def workspace_terms(_n: int, program: str) -> dict[str, int]:
    """W: a shared template's exact peak written bits over every row."""
    return {"W": _shared(program)[1]}
