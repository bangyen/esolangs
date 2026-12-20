"""Named witnesses for the generated resource bounds."""

from scripts.docs.evidence import dense
from tests.support.witness_tables import asymmetric


# Symmetric tables count set inputs, so the positional maxima need
# asymmetric witnesses: parity, zero, one and AND with row 1 flipped.
# From n = 4 those share subtables; a dense table leaves the diagram none.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    table = dense(n)
    if n == 2:
        # AND alone returns accumulator 2^n to the row of commands.
        return (*asymmetric(n), table, "0001")
    if n >= 7:
        # Ending in "10" sends row 1...10 round the longest lane, attaining 7T+4n+32.
        return (*asymmetric(n), table, table[:-2] + "10")
    return (*asymmetric(n), table)
