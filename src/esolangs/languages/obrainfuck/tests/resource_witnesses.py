"""Tables attaining oBrainfuck's bounds where two rows share a cell."""

import random


def resource_tables(n: int) -> tuple[str, ...]:
    """Return the size and step witness, then the workspace one."""
    if n < 5:
        return ()
    cells = 1 << (n - 1)
    # 11 and 01 balance the two shifts; 01 is the slowest code to select
    # (cell T/2 - 6) and to clear (the four cells right of its neighbour).
    tail = (0, 2, 3, 4, 5)
    codes = ["11"] * (cells - 6) + ["01" if i in tail else "11" for i in range(6)]
    spare = cells // 2 - (n == 5) * 1 - len(tail)
    for i in random.Random(n).sample(range(cells - 6), spare):
        codes[i] = "01"
    return "".join(codes), "11" * (cells - 1) + "10"
