"""Source counts for the counted templates' steps and written bits."""

#: Only a counted template ends by testing P's last entry.
_COUNTED_TAIL = ",v[,!!],"


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Flag a counted template.

    Each of its loops leaves an empty queue in front, so a body runs at
    most once: every command runs once, plus a retest per input's two loops.
    """
    return {"C": int(program.endswith(_COUNTED_TAIL))}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Flag a counted template and count its ``!``, the only queue maker.

    Each ``!`` runs at most once, so the queues number at most E plus the
    start queue and its parent.
    """
    return {**execution_terms(_, program), "E": program.count("!")}
