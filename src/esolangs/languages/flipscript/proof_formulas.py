"""Command and workspace prices for the diagram and the packed lookup."""

from esolangs.languages.flipscript._sweep import PREFIX_BITS


def sweep_steps(n: int, prefix: int) -> int:
    """Count both directions of each pass, including expired decay lines."""
    height = n - prefix
    groups = 1 << height
    header = 61 + 2 * (prefix - 10)
    total = header + 3 + height + 3 * (height - 1) + groups * (5 * height + 3)
    for level in range(1, height + 1):
        timers = level - 1
        visits = height * timers - timers * (timers - 1) // 2
        forward = height * (2 + timers) + visits
        if level == height:
            forward += timers + 3
            lines = 6 + 2 * timers
        else:
            forward += timers + 11 + 2 * (height - level - 1)
            lines = 10 + 2 * timers
        total += (forward + (height - 1) * lines) * (groups >> level)
    return total


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Count the decoder, including one selected bank and both jumps."""
    if n > 62:
        return {"E": sweep_steps(n, PREFIX_BITS)}
    if n < 6:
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
    if "down num Q=input" in program:
        # Every decay is visited; both zero and one cost one retained bit.
        lines = program.splitlines()
        variables += 96 * (5 + int("down num N=" in program))
        variables += sum(
            (i.bit_length() or 1) + 1
            for i, line in enumerate(lines)
            if line.startswith("down decay(")
        )
        variables += 2 * int("down num N=" in program)
    return {"V": variables, "R": program.count("\n") + 1}
