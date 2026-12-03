"""Named witnesses for the generated resource bounds."""

from tests.proofs._witnesses import _seeded
from tests.support.witness_tables import parity as _parity


def tagged_pool(n: int) -> str:
    """Keep distinct word signals live across the two orders of each sibling pair."""
    width = 2
    while width + width.bit_length() - 1 < n:
        width *= 2
    count = (1 << n) // (2 * width)
    words = [f"{2 * i + 1:0{width}b}" for i in range(count)]
    return "".join(words) + "".join(words[i ^ 1] for i in range(count))


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    width = 1 << n
    if n >= 8:
        # Parity reaches 2n+1 at n=8; dense tables exercise pool admission
        # and constants use only their clock gate.
        corpus = (_seeded(n, 1), _parity(n), "1" * width)
        return (*corpus, tagged_pool(n)) if n == 17 or n >= 19 else corpus
    return None


def small_area_tables(n: int) -> tuple[str, ...]:
    """Supply the first maximizing rectangle in each small-table census."""
    first = ("00", "1000", "01000110", "0001000001000110")
    return (first[n - 1],) if 1 <= n <= len(first) else ()
