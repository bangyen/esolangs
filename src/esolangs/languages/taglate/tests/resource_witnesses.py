"""Named witnesses for the generated resource bounds."""

import random


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger.

    Every sixteen-row leaf at 2^15 or more fills the queue; a leaf of zeros
    adds the base that takes the most characters and commands.
    """
    if n < 3:
        return ("10",) if n == 1 else ("1001",)
    rows = min(16, 1 << n)
    tail = random.Random(n)
    leaves = [
        "1" + format(tail.getrandbits(rows - 1), f"0{rows - 1}b")
        for _ in range((1 << n) // rows)
    ]
    full = "".join(leaves)
    return (full, "0" * rows + full[rows:]) if n > 4 else (full,)
