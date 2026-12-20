"""Command and workspace bounds from significant source."""


def source_terms(_: int, program: str) -> dict[str, int]:
    """Count significant source characters."""
    return {"S": len("".join(program.split()))}


def folded_overhead(n: int) -> int:
    """Characters of a full-support folded scan besides its steps and hops."""
    levels = (n - 1) // 2
    cells = 5 * (1 << (n - levels)) + 15 * (1 << levels)
    return cells + 8 * n - levels + 23 - 3 * (n % 2)


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """B: a folded scan has B + T characters and one for each hop."""
    return {"B": folded_overhead(n)}


def corridor_cells(n: int) -> int:
    """Most cells a shipped corridor paints: the filter's, or the fold's limit."""
    return min((2 << n) // n, (folded_overhead(n) + 2) // 3 - n)


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """W: that many lane cells, the ant, the extent and the cursor, in bits."""
    cells = corridor_cells(n)
    width = (cells - 1).bit_length()
    cursor = (4 * cells + 3 * n + (1 << n) - 3).bit_length()
    return {"W": (cells + 2) * width - (1 << width) + 3 * cells + 9 + cursor}
