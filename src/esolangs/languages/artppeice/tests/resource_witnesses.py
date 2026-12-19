"""Full positional lookups for exact resource bounds."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """Keep every weight and avoid zero entries in the first two passes.

    From n = 8 a seeded random table too: it uses every packed pattern,
    so the packed lookups cost their most and the shortest route ships.
    """
    tables = ("1" * ((1 << n) - 2) + "01",)
    if n >= 8:
        tables += (f"{Random(n).getrandbits(1 << n):0{1 << n}b}",)
    return tables
