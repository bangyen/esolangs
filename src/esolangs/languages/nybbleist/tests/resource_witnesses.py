"""Named witnesses for the generated resource bounds."""

import random


def workspace_witness(n: int) -> str:
    """Every nybble opens with a 1: four bits a deque entry, no constant half."""
    rng = random.Random(n)
    return "".join(
        "1" + "".join(rng.choice("01") for _ in range(3)) for _ in range(1 << (n - 2))
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (workspace_witness(n),) if n >= 3 else ()
