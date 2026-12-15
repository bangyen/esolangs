"""Resource maxima witnesses for OwO."""

from __future__ import annotations


def resource_tables(n: int) -> tuple[str, ...]:
    """Every input essential, 01 and 10 pairs tied, the last pair 10."""
    if n == 1:
        return ("01",)
    pairs = 1 << (n - 1)
    last = (pairs - 1).bit_count() & 1
    return ("".join("10" if i.bit_count() & 1 == last else "01" for i in range(pairs)),)
