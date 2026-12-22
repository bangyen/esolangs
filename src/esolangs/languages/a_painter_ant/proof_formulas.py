"""Command and workspace bounds from significant source."""


def folded_overhead(n: int) -> int:
    """Characters of a full-support folded scan besides its steps and hops."""
    levels = (n - 1) // 2
    cells = 5 * (1 << (n - levels)) + 15 * (1 << levels)
    return cells + 8 * n - levels + 23 - 3 * (n % 2)


def corridor_cells(n: int) -> int:
    """Most cells a shipped corridor paints: the filter's, or the fold's limit."""
    return min((2 << n) // n, (folded_overhead(n) + 2) // 3 - n)
