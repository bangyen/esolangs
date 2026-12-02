"""Attaining tables for Container's finite size regimes."""


def alternating_with_defect(n: int, defect: int, start: int) -> str:
    """Alternate bits except at a single transition."""
    return alternating_with_defects(n, (defect,), start)


def alternating_with_defects(n: int, defects: tuple[int, ...], start: int) -> str:
    """Alternate except at the listed transition rows."""
    return "".join(
        str((row ^ start ^ sum(row >= defect for defect in defects)) & 1)
        for row in range(1 << n)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the longest one-input tree or a threshold-race witness."""
    if n == 1:
        return ("10",)
    if 2 <= n <= 5:
        return (alternating_with_defect(n, 1, 0),)
    if n == 6:
        return (alternating_with_defect(n, (1 << n) - 2, 1),)
    if n == 7:
        return (alternating_with_defects(n, (7, 9, 98), 1),)
    if n == 8:
        return (alternating_with_defects(n, (7, 55, 93, 98, 178, 237), 1),)
    return ()
