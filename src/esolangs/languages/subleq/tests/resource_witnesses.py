"""Named witnesses for the generated resource bounds."""

from tests.proofs._packed_subtract import bit_witness
from tests.proofs._witness_builders import _sbleq_worst
from tests.proofs._witnesses import _subleq_packed_worst, _subleq_worst


# n = 10..14: the hashed table ships the packed decoder at its widest.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        *((bit_witness(n),) if n <= 9 else ()),
        *((_subleq_worst(n),) if n >= 3 else ()),
        *((_subleq_packed_worst(n),) if 10 <= n <= 14 else ()),
        *((_sbleq_worst(n),) if n >= 15 else ()),
    )
