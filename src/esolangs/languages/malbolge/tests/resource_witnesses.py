"""Named witnesses for the generated resource bounds."""

import random

from tests.proofs._witness_builders import _malbolge_stub
from tests.proofs._witnesses import SparseRows
from tests.proofs.deep.execution import _dense


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    width = 1 << n
    # Straight-line code: all 10 tables tie at every n measured; the
    # all-zeros or alternating label reaches the longest stub.
    return (_dense(n), _malbolge_stub(n), "0" * width)


def sparse_rows(n: int) -> tuple[SparseRows, ...]:
    """Exercise the packed seventeen-input decoder on named rows."""
    packed = random.Random(68002).randbytes(1 << (n - 3))
    table = "".join(f"{byte:08b}" for byte in packed)
    rows = (0, 1, 2, 3, 7183, 39951, 82016, 89100, 89101, 89102, 105484, (1 << n) - 1)
    return (SparseRows(table, rows, 89100),)
