"""Attaining tables for Container's finite size regimes."""


def alternating_with_defect(n: int, defect: int, start: int) -> str:
    """Alternate bits except at a single transition."""
    return "".join(str((row & 1) ^ start ^ (row >= defect)) for row in range(1 << n))


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the longest one-input tree or a threshold-race witness."""
    if n == 1:
        return ("10",)
    if 2 <= n <= 5:
        return (alternating_with_defect(n, 1, 0),)
    if n == 6:
        return (alternating_with_defect(n, (1 << n) - 2, 1),)
    return ()
