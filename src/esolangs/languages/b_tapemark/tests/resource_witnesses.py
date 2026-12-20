"""Named witnesses for the generated resource bounds."""

import random

from tests.support.witness_tables import asymmetric
from tests.support.witness_tables import parity as _parity


def full_chain(n: int, count: int | None = None) -> str:
    """An ``N`` at every fourth cell: a full column at each width, 4 and up.

    ``count`` keeps only the first few, all in the first column at width 4.
    """
    rng = random.Random(0)
    last = 1 << (n - 1) if count is None else 4 * count
    if n >= 10:
        # Folded twice, 11 more letters fill a column each, and the race stays
        # with one fold; a column of digits keeps every input essential.
        others = [f"{v:04b}" for v in range(1, 15) if v not in (3, 10, 12)]
        quads = [
            "1100"
            if j % 4 == 0
            else rng.choice("01") * 4
            if j % 16 == 1
            else others[j % 16 - 2 - j % 16 // 4]
            for j in range(1 << (n - 2))
        ]
        return "".join(quad[at] for at in range(4) for quad in quads)
    cells = [
        "10" if j % 4 == 0 and j < last else rng.choice("01") * 2
        for j in range(1 << (n - 1))
    ]
    return "".join(cell[0] for cell in cells) + "".join(cell[1] for cell in cells)


# The last input ignored, then parity with one row flipped: symmetric tables
# race the counted layout, so asymmetric ones witness the positional maxima.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    # One N at the first cell is the longest row at n = 6.
    chained = (full_chain(n),) if n >= 4 else ()
    chained += (full_chain(n, 1),) if 6 <= n < 10 else ()
    return ((_parity(n - 1) * 2,) if n >= 3 else ()) + asymmetric(n) + chained
