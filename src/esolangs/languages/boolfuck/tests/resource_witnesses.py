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


# Parity with row 0 flipped: a symmetric count table, one flip short.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        size_witness(n),
        "1" + _parity(n)[1:],
        *(("0000000010010110",) if n == 4 else ()),
        *((_boolfuck_flip(n),) if n >= 3 else ()),
    )
