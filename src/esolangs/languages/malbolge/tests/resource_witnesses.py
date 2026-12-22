"""Named witnesses for the generated resource bounds."""

import random

from tests.proofs._witnesses import SparseRows


def sparse_rows(n: int) -> tuple[SparseRows, ...]:
    """Exercise the packed seventeen-input decoder on named rows."""
    packed = random.Random(68002).randbytes(1 << (n - 3))
    table = "".join(f"{byte:08b}" for byte in packed)
    rows = (
        0,
        1,
        2,
        3,
        7183,
        39951,
        82016,
        84982,
        89100,
        89101,
        89102,
        105484,
        (1 << n) - 1,
    )
    return (SparseRows(table, rows, 84982),)
