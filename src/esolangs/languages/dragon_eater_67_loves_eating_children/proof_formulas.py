"""Source counts for the counted templates; a shared template's exact terms."""

from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_bounds,
)

#: Only a counted template ends by testing P's last entry.
_COUNTED_TAIL = ",v[,!!],"


def execution_terms(n: int, program: str) -> dict[str, int]:
    """X: the exact worst steps of any route but the plain tree."""
    return {"X": _shared(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the exact peak of any route but the plain tree."""
    return {"W": _shared(n, program)[1]}


def _shared(n: int, program: str) -> tuple[int, int]:
    """Exact bounds where the tree formulas do not apply (shared.py).

    Only a shared template starts by building ``X = [E, hot]``: ``!v!v``.
    From n=6 the chunked tree may ship, whose chunk queue and decoder the
    tree formulas miss (n=11: 1,132 steps against their 343).
    """
    shared = program.startswith("!v!v!^!.^")
    if shared or n >= 6 or program.endswith(_COUNTED_TAIL):
        return shared_bounds(program)
    return 0, 0
