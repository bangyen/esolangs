"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity as _parity


# Odd parity (complemented at even n) ties and ends 01, so every other row
# carries a label and row T - 1 tests them all on the way to the 1 halt line.
# Swapping its first two rows keeps that and leaves the shared route longer.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 2:
        return ()
    table = _parity(n) if n % 2 else _parity(n).translate({48: 49, 49: 48})
    return (table[1] + table[0] + table[2:],)
