"""Command and workspace prices for the diagram and the packed lookup."""


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Count the decoder, including one selected bank and both jumps."""
    if not 6 <= n <= 62:
        return {"E": 2 * n + 3}
    g = min(9, n)
    high = n - g
    flags = ((1 << g) - 1) // 48
    # Start, Y and D reads, six setup lines, flags, word assignment and extraction.
    single = 1 + (2 * (g - 4) - 1) + 13 + 6 + 3 * flags + 1 + 3
    return {"E": single + (2 * high + 2 if high else 0)}


def workspace_terms(_n: int, program: str) -> dict[str, int]:
    """Price the live binary64 variables and the terminal line and input cursors."""
    variables = 96
    if "num W=" in program:
        flags = program.count("=X-")
        dispatch = 2 if "jump J" in program else 0
        # Eight fixed variables and the flags. P0, P1 and P2 each add a name byte.
        variables = 96 * (8 + flags + dispatch) + 24
    return {"V": variables, "R": program.count("\n") + 1}
