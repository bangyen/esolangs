"""Named witnesses for the generated resource bounds."""

from esolangs.generation.helpers import permute_truth_table
from scripts.docs.evidence import dense
from tests.proofs._witnesses import _eval_alternating_upper
from tests.support.witness_tables import parity


def _parity_flipped(n: int) -> str:
    """Parity with row 2 flipped: not symmetric, so it keeps the literal table."""
    table = parity(n)
    return table[:2] + "10"[int(table[2])] + table[3:]


def _gray_alternating_dense(n: int) -> str:
    """A one-run per pair in the stored upper half over dense lower bits.

    The upper half stores ``1010..`` after the Gray layout, the two-stack
    build's worst; the dense half leaves the diagram no subtable to share.
    """
    half = 1 << n - 1
    rank = {i ^ (i >> 1): i for i in range(half)}
    upper = "".join("0" if rank[j] % 2 else "1" for j in range(half))
    return permute_truth_table(dense(n - 1) + upper, tuple(reversed(range(n))))


# The two-stack build's worst: a run of ones per pair in the upper half.
# Parity reached the size bound; it now counts, and one flipped row does not;
# both parity witnesses now share subtables, so a dense lower half attains it.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 4:
        return ()
    return (_eval_alternating_upper(n), _parity_flipped(n), _gray_alternating_dense(n))
