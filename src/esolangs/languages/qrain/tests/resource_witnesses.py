"""Witness tables for Qrain's finite resource maxima."""

from itertools import product


def resource_tables(n: int) -> tuple[str, ...]:
    """Return maximizers for execution, workspace and source size."""
    if n == 4:
        return (
            "".join(
                str(int((not (c and d) if b else c or not d) if a else b ^ c ^ d))
                for a, b, c, d in product((False, True), repeat=4)
            ),
        )
    return {
        1: ("01", "10"),
        2: ("1110", "1010", "1001"),
        3: ("11111110", "10111011", "10010110"),
        5: (f"{0xBE6E699B:032b}",),
    }.get(n, ())
