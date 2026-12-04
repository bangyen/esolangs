"""Source counts for the counted programs' commands and written bits."""

from esolangs.languages.monotonic_boolfuck.generator import _PRINT_BLOCK


def source_terms(_: int, program: str) -> dict[str, int]:
    """Flag a counted program and count the cells its setup sets.

    A counted program sets its block cells walking left from the top one,
    so it alone opens ``1<``; trees open ``1>`` or read at once.  Its
    setup sets one cell per ``1`` and each set input one read cell more.
    """
    return {**execution_terms(_, program), "O": program.count("1")}


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Flag a counted program, which runs its whole setup once."""
    counted = program.startswith("1<") and program.endswith(_PRINT_BLOCK)
    return {"C": int(counted)}
