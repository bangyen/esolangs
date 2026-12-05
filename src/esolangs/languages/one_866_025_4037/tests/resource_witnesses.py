"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity as _parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables: tuple[str, ...] = ()
    if n >= 2:
        # Parity with row 1 flipped: not symmetric, still no equal halves.
        flipped = _parity(n)
        tables += (flipped[0] + "10"[int(flipped[1])] + flipped[2:],)
    return tables
