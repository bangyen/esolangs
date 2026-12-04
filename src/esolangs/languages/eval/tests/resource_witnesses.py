"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _eval_alternating_upper
from tests.support.witness_tables import parity


def _parity_flipped(n: int) -> str:
    """Parity with row 2 flipped: not symmetric, so it keeps the literal table."""
    table = parity(n)
    return table[:2] + "10"[int(table[2])] + table[3:]


# The two-stack build's worst: a run of ones per pair in the upper half.
# Parity reached the size bound; it now counts, and one flipped row does not.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_eval_alternating_upper(n), _parity_flipped(n)) if n >= 4 else ()
