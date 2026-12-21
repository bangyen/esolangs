"""Named witnesses for the generated resource bounds."""

from random import Random

from tests.proofs._witnesses import _seeded
from tests.support.witness_tables import parity as _parity


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    width = 1 << n
    if n >= 8:
        # Parity is a ladder of n+1 generations; a seeded table is a lookup.
        return (_seeded(n, 1), _parity(n), "1" * width)
    return None


def area_tables(n: int) -> tuple[str, ...]:
    """Return a table filling the widest rectangle at each arity."""
    if n <= 3:
        return (("00", "0010", "00011001")[n - 1],)
    # Random bits name every block; smaller tables need no letter past 0 and 1.
    bits = 1 << n
    return (f"{Random(0).getrandbits(bits):0{bits}b}",)
