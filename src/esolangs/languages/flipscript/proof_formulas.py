"""Command and workspace prices for the diagram and the packed lookup."""

from esolangs.languages.flipscript._gray import _names


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Price the live binary64 variables and the terminal line and input cursors."""
    if "flip(TAILA==1)" in program:
        matched, tails = _names(n)
        variables = sum(88 + 8 * len(name) for name in [*matched, *tails])
        return {"V": variables + 97, "R": program.count("\n") + 1}
    variables = 96
    if "num W=" in program:
        flags = program.count("=X-")
        dispatch = 2 if "jump J" in program else 0
        # Eight fixed variables and the flags. P0, P1 and P2 each add a name byte.
        variables = 96 * (8 + flags + dispatch) + 24
    return {"V": variables, "R": program.count("\n") + 1}
