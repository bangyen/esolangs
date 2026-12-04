"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _low_one


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n >= 7:
        return (_low_one(n), "0110" + "0" * ((1 << n) - 4))
    return (_low_one(n),)
