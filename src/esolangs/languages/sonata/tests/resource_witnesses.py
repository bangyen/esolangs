"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _low_one
from tests.support.witness_tables import dense


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n >= 7:
        # Past nine inputs only a table with every block fills the rules.
        return (_low_one(n), "0110" + "0" * ((1 << n) - 4), dense(n))
    return (_low_one(n),)
