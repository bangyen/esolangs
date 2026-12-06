"""Named witnesses for the generated resource bounds."""

from tests.proofs._witness_builders import _befunge_worst
from tests.support.witness_tables import parity as _parity


def _folded_worst(n: int) -> str:
    """A high constant half over all-essential parity: the longest fold run."""
    half = 1 << (n - 1)
    return "".join(str(i.bit_count() & 1) for i in range(half)) + "1" * half


def _quartered_worst(n: int) -> str:
    """A high constant quarter over all-essential parity: the longest quarter run."""
    quarter = 1 << max(0, n - 2)
    return "1" * quarter + "".join(str(i.bit_count() & 1) for i in range(3 * quarter))


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_befunge_worst(n), _folded_worst(n), *_quarter(n))


def _quarter(n: int) -> tuple[str, ...]:
    return (_quartered_worst(n),) if n >= 2 else ()


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    # Straight-line code over the inputs that matter; parity has all, and
    # the longest scaling text needs a layout parity misses at n = 11, 12.
    return (_parity(n), _befunge_worst(n), _folded_worst(n), *_quarter(n))
