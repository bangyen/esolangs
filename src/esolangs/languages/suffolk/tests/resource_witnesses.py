"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _suffolk_worst


# From n = 7 the sweep's worst shares; swapped, it ships one shorter.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 4:
        return _suffolk_worst(n), "1101010101010101"
    if n < 3:
        return ()
    worst = _suffolk_worst(n)
    return (worst, "10" + worst[2:]) if n >= 7 else (worst,)
