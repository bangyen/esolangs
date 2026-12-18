"""Snapshot-bit bounds."""


def _regex_chars(n: int) -> int:
    """Sum the counted-or-literal regex widths across the halving levels."""
    if n <= 3:
        return (1 << n) - 1
    # For exponents 3..30, floor(i log10(2)) = floor(3i/10).
    # The quotient's full decades contribute 15q(q-1)+9q; the last
    # decade adds 3q per term and crosses the local widths at i=4 and 7.
    compact = min(n, 31)
    q, r = divmod(compact, 10)
    digits = 15 * q * (q - 1) + 9 * q + 3 * q * r + max(0, r - 4) + max(0, r - 7)
    # Above exponent 30 each term uses only full 2^31 chunks of width 13.
    return 4 * compact - 5 + digits + 13 * ((1 << max(0, n - 31)) - 1)


def _constant(program: str) -> bool:
    return program.startswith(("readto a\nreadto a\n", "readto a\nsend z\n"))


def execution(n: int, program: str) -> int:
    """Worst commands of the route ``program`` took.

    The constant reader runs n + 7 and the loop 8n + 12.  The halving
    reads every input and runs eight lines per tested input and three per
    ignored one, plus ten.  The tree's ``skip``/``skipq`` always open a
    block on the next line, so every jump is forward and no line runs
    twice: its line count bounds it.  A path drifting into a shared
    subtree runs one close per earlier reference, so trees reach 139 at
    n=13 (notes/easy-exact/inject_n13_139.txt), past any 9n + c.
    """
    if _constant(program):
        return n + 7
    if program.startswith("L;"):
        return 8 * n + 12
    if "\ninject t=" in program:
        tested = program.count("skipq") // 2
        return n + 8 * tested + 10 + 3 * (n - tested)
    return program.count("\n") + 1


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """Mark the literal-tail construction."""
    return {"C": int(_constant(program))}
