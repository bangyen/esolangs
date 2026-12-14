"""Resource maxima witnesses for OwO."""

from __future__ import annotations


def resource_tables(n: int) -> tuple[str, ...]:
    """Return worst-case scaling, execution, and workspace witnesses."""
    t = 1 << n
    if n < 4:
        return ("0" * (t - 1) + "1",)
    return ("11" * (t // 4 - 1) + "10" * (t // 4) + "11",)
