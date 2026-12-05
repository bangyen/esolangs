"""Named witnesses for Very logical esolang resource bounds."""

from tests.support.witness_tables import dense, mod3_narrow, parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Return shared-route tables: parity, a narrow residue, a constant."""
    tables = (parity(n), dense(n), "0" * (1 << n))
    return (*tables, mod3_narrow(n)) if n >= 2 else tables
