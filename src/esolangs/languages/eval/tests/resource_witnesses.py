"""Named witnesses for the generated resource bounds."""

from scripts.docs.evidence import dense
from tests.support.witness_tables import parity


def _parity_flipped(n: int) -> str:
    """Parity with row 2 flipped: not symmetric, so it keeps the literal table."""
    table = parity(n)
    return table[:2] + "10"[int(table[2])] + table[3:]


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (dense(n), _parity_flipped(n)) if n >= 4 else ()
