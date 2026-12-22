"""Named witnesses for the generated resource bounds."""

import random

from tests.support.witness_tables import parity as _parity


# Odd parity (complemented at even n) ties and ends 01, so every other row
# carries a label and row T - 1 tests them all on the way to the 1 halt line.
# Swapping its first two rows keeps that and leaves the shared route longer.
# At n=5 that table's reversal is shorter and runs instead; swapping rows
# T/2 - 4 and T/2 - 3 keeps its own route and reaches both bounds at n=3..5.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 2:
        return ()
    table = _parity(n) if n % 2 else _parity(n).translate({48: 49, 49: 48})
    tables: tuple[str, ...] = (table[1] + table[0] + table[2:],)
    if n >= 3:
        i = (1 << (n - 1)) - 4
        tables += (table[:i] + table[i + 1] + table[i] + table[i + 2 :],)
    if n < 6:
        return tables
    held = 0 if n < 7 else 1 if n < 9 else 2 if n < 14 else 3
    return (*tables, _even_cells(n, held))


def _even_cells(n: int, held: int) -> str:
    """Use each cell of 2^held answers equally often, in a random order.

    No default is commoner than it must be, the last two rows differ, and the
    last answer is 1, whose halt line is longer.
    """
    size, rows = 1 << held, 1 << (n - held)
    cells = list(range(1 << size)) * (rows >> size)
    random.Random(n + 2).shuffle(cells)
    for end, wanted in ((-1, lambda cell: cell % 2), (-2, lambda cell: cell % 2 == 0)):
        at = next(i for i, cell in enumerate(cells) if wanted(cell))
        cells[at], cells[end] = cells[end], cells[at]
    return "".join(f"{cell:0{size}b}" for cell in cells)
