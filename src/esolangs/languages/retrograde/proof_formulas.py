"""Source terms of a shared-route template; zero for the tree."""

from esolangs.languages.retrograde.shared import shared_bounds


def _shared(program: str) -> tuple[int, int]:
    """Only the shared route spaces its inputs ``k + 1 >= 2`` cells apart.

    The tree's first slot is followed by one ``>``; at one input the shared
    route is never shorter (14 chars against at most 9).
    """
    return shared_bounds(program) if program[1:3] == ">>" else (0, 0)


def size_terms(n: int, _program: str) -> dict[str, int]:
    """B, M: a full lookup's branched and walked inputs."""
    branched = min(n, max(1, (n - 2) // 2))
    return {"B": branched, "M": n - branched}


def lookup_terms(n: int, program: str) -> dict[str, int]:
    """B, M as in :func:`size_terms`; Q: a lookup program.

    Only the lookup's one-arm steps right before its closing brace test.
    """
    return {**size_terms(n, program), "Q": int(">*}{*" in program)}


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Return E, C and the lookup's terms.

    E is a shared template's exact worst commands over every row; C the
    complement route's trailing toggle, the one ``/`` a program ends on.
    """
    return {
        "E": _shared(program[: len(program) - program.endswith("/")])[0],
        "C": int(program.endswith("/")),
        **lookup_terms(n, program),
    }


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: a shared template's exact peak written bits over every row."""
    return {"W": _shared(program)[1], **lookup_terms(n, program)}
