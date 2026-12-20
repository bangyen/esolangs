"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import asymmetric, dense


# Symmetric tables count set inputs, so the positional maxima need
# asymmetric witnesses: parity, zero, one and AND with row 1 flipped.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    # Parity's repeats pack to nothing; a dense table keeps every level full.
    return asymmetric(n) if n < 7 else (*asymmetric(n), dense(n))
