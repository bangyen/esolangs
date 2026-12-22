"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity


def _parity_flipped(n: int) -> str:
    """Parity with row 2 flipped: not symmetric, so it keeps the literal table."""
    table = parity(n)
    return table[:2] + "10"[int(table[2])] + table[3:]
