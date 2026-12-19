"""Named witnesses for the generated resource bounds."""

from random import Random

from tests.proofs._witnesses import _seeded
from tests.support.witness_tables import parity as _parity


def tagged_pool(n: int) -> str:
    """Keep distinct word signals live across the two orders of each sibling pair."""
    width = 2
    while width + width.bit_length() - 1 < n:
        width *= 2
    count = (1 << n) // (2 * width)
    words = [f"{2 * i + 1:0{width}b}" for i in range(count)]
    # The last matrix column sees both polarities in the two halves.
    words = [word[:-2] + word[-1] + word[-2] for word in words]
    return "".join(words) + "".join(words[i ^ 1] for i in range(count))


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    width = 1 << n
    if n >= 8:
        # Parity reaches 2n+1 at n=8; dense tables exercise pool admission
        # and constants use only their clock gate.
        return (_seeded(n, 1), _parity(n), "1" * width)
    return None


def area_tables(n: int) -> tuple[str, ...]:
    """Return a maximizing default rectangle at each arity."""
    first = ("00", "1000", "01000110", "0001000001000110")
    if n <= len(first):
        # The second holds n = 4's workspace maximum.
        return (first[n - 1], *(("1111111000000001",) if n == 4 else ()))
    if n >= 17:
        return (tagged_pool(n),)
    bits = 1 << n
    return (f"{Random(2 if n == 5 else 1847).getrandbits(bits):0{bits}b}",)
