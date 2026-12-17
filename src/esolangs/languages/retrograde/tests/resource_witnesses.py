"""Named witnesses for Retrograde resource bounds."""

import random

from esolangs.generation.projection import essential_inputs


def size_witness(n: int) -> str:
    """Half ones, every input essential: the lookup's full price."""
    rng = random.Random(n)
    while True:
        cells = ["1"] * (1 << (n - 1)) + ["0"] * (1 << (n - 1))
        rng.shuffle(cells)
        table = "".join(cells)
        if len(essential_inputs(table, n)) == n:
            return table


def resource_tables(n: int) -> tuple[str, ...]:
    """Preserve a full branch at each new level and reverse on row zero."""
    if n == 1:
        return ("10",)
    first, second = "1110", "1011"
    for _ in range(n - 2):
        first, second = first + second, second + first
    return (first, size_witness(n)) if n >= 3 else (first,)
