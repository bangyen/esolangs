"""Named witnesses for Very logical esolang resource bounds."""

from tests.support.witness_tables import dense, mod3_narrow, on_inputs, parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Return shared-route tables: parity, a narrow residue, a constant."""
    tables = (parity(n), dense(n), "0" * (1 << n))
    if n == 8:
        # A level for ignored inputs 4-6 outweighs the entries it saves: 699
        # chars.  Parity over a constant half unfolds a binding after a read.
        tables += (
            on_inputs("11011000001011000000011111001101", (0, 1, 2, 3, 7), n),
            "0" * 128 + parity(7),
        )
    return (*tables, mod3_narrow(n)) if n >= 2 else tables
