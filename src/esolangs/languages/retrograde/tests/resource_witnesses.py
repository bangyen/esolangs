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


def execution_witness(n: int) -> str:
    """A lookup whose walked row lands on a full first block.

    With one branched input a full block holds over half the ones, so the
    table is stored complemented: block 0 keeps one zero at its end and
    block 1 a middle pair, which keeps every input essential.
    """
    b = max(1, (n - 2) // 2)
    size = 1 << (n - b)
    if b == 1:
        half = size // 2
        return "1" * (size - 1) + "0" * half + "11" + "0" * (half - 1)
    rng = random.Random(n)
    while True:
        rest = "".join(rng.choice("0001") for _ in range((1 << n) - size))
        table = "1" * size + rest
        if table.count("1") * 2 <= len(table) and len(essential_inputs(table, n)) == n:
            return table


def resource_tables(n: int) -> tuple[str, ...]:
    """Preserve a full branch at each new level and reverse on row zero."""
    if n == 1:
        return ("10",)
    first, second = "1110", "1011"
    for _ in range(n - 2):
        first, second = first + second, second + first
    return (first, size_witness(n), execution_witness(n)) if n >= 3 else (first,)
