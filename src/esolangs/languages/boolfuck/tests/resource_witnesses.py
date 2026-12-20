"""Named witnesses for the generated resource bounds."""

import random

from tests.proofs._witnesses import _boolfuck_flip
from tests.support.witness_tables import parity as _parity


def size_witness(n: int) -> str:
    """Every lookup block opens with a 1 and holds half ones: T/2 in all."""
    split = max(0, (n - 3) // 2)
    half = 1 << (n - split - 1)
    rng = random.Random(n)
    blocks = []
    for _ in range(1 << split):
        rest = ["1"] * (half - 1) + ["0"] * half
        rng.shuffle(rest)
        blocks.append("1" + "".join(rest))
    return "".join(blocks)


def small_witness(n: int) -> str:
    """The exhaustive execution maxima at n=2..4."""
    width = 1 << n
    if n == 2:
        return "0111"
    return "1" * (width // 2 - 1) + "0" * (width // 2) + "1"


def leaf_witness(n: int) -> str:
    """A full lookup leaf, the workspace peak, beside sparse ones."""
    if n == 4:  # Every table run (2026-12-19).
        return "1000000001111111"
    if n == 5:
        return "1101111111111111" + "0000000100000000"
    if n == 6:
        return "10" + "1" * 30 + "0" * 28 + "1000"
    # From n=7 four leaves or more: the other three hold under T/4 ones.
    block = 1 << (n - (n - 3) // 2)
    rest = (1 << n) - block
    ones = set(random.Random(n).sample(range(rest), rest // 4))
    return "1" * block + "".join("01"[i in ones] for i in range(rest))


# Parity with row 0 flipped: a symmetric count table, one flip short.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        size_witness(n),
        *((leaf_witness(n),) if n >= 4 else ()),
        "1" + _parity(n)[1:],
        *(("0000000010010110",) if n == 4 else ()),
        *((_boolfuck_flip(n),) if n >= 3 else ()),
        *((small_witness(n),) if 2 <= n <= 4 else ()),
    )
