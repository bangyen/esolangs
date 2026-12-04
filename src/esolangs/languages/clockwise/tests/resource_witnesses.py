"""Named witnesses for the generated resource bounds."""

from scripts.docs.evidence import dense
from tests.support.witness_tables import asymmetric


# Symmetric tables count set inputs, so the positional maxima need
# asymmetric witnesses: parity, zero, one and AND with row 1 flipped.
# From n = 4 those share subtables; a dense table leaves the diagram none.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (*asymmetric(n), dense(n))
