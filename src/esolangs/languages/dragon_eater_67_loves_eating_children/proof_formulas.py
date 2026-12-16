"""Source counts for the counted templates; a shared template's exact terms."""

from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_bounds,
)

#: Only a counted template ends by testing P's last entry.
_COUNTED_TAIL = ",v[,!!],"


def execution_terms(n: int, program: str) -> dict[str, int]:
    """Flag a counted template.

    Each of its loops leaves an empty queue in front, so a body runs at
    most once: every command runs once, plus a retest per input's two loops.
    X: a shared or chunked template's exact worst steps (shared.py:shared_bounds).
    """
    return {"C": int(program.endswith(_COUNTED_TAIL)), "X": _shared(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Flag a counted template and count its ``!``, the only queue maker.

    Each ``!`` runs at most once, so the queues number at most E plus the
    start queue and its parent.  W: a shared or chunked template's exact peak.
    """
    return {
        "C": int(program.endswith(_COUNTED_TAIL)),
        "E": program.count("!"),
        "W": _shared(n, program)[1],
    }


def _shared(n: int, program: str) -> tuple[int, int]:
    """Exact bounds where the counted and tree formulas do not apply.

    Only a shared template starts by building ``X = [E, hot]``: ``!v!v``.
    From n=11 the chunked tree may ship, whose chunk queue and decoder the
    tree formulas miss (n=11: 1,132 steps against their 343).
    """
    shared = program.startswith("!v!v!^!.^")
    chunked = n >= 11 and not program.endswith(_COUNTED_TAIL)
    return shared_bounds(program) if shared or chunked else (0, 0)
