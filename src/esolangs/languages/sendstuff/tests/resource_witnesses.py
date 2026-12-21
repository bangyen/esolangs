"""Named witnesses for the generated resource bounds."""

from itertools import product
from random import Random

from tests.proofs._witnesses import _sendstuff_worst


def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n < 3:
        return ()
    return (_sendstuff_worst(n), *((balanced(n),) if n >= 5 else ()))


def balanced(n: int) -> str:
    """Use every function of the widest full layer equally often, in distinct pairs.

    The layer above it is a whole tree, so every name past the 64 most
    referenced has as many references as the layer's width allows.
    """
    depth = next(d for d in range(n) if d + 1 >= 1 << (n - d - 1))
    width = 1 << (n - depth - 1)
    words = [f"{index:0{width}b}" for index in range(1 << width)]
    count, size = 1 << depth, len(words)
    if 2 * count == size:
        return "".join(words)
    return "".join(
        words[i] + words[(i + shift) % size]
        for shift in range(1, count // size + 1)
        for i in range(size)
    )


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining Boolean shapes and the existing resource witnesses."""
    other = _other_witnesses(n)
    if n <= 2:
        return (*other, ("10", "0110")[n - 1])
    if n == 3:
        table = "".join(
            str(int((b or not c) if a else b and c))
            for a, b, c in product((False, True), repeat=3)
        )
        return (*other, table)
    if n == 4:
        table = "".join(
            str(int(c ^ b if a else c and (d ^ b)))
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (*other, table)
    return (*other, size_witness(n))


def size_witness(n: int) -> str:
    """Cover each short label once, then spend surplus edges on wide labels.

    From eight inputs any dense table whose last word is 10000 or more.
    """
    if n >= 8:
        return f"{Random(1847).getrandbits((1 << n) - 1):0{(1 << n) - 1}b}1"
    bottom = ("00", "01", "10", "11")
    if n == 5:
        pairs = sorted(
            ((a, b) for a, b in product(bottom, repeat=2) if a != b),
            key=lambda pair: -sum(bits[0] == bits[1] for bits in pair),
        )
        return "".join(a + b for a, b in pairs[:8])
    four_rows = [a + b for a, b in product(bottom, repeat=2)]
    constants = ("0000", "1111")
    nonconstant = [table for table in four_rows if table not in constants]
    wide = [*constants, *nonconstant[6:]]
    cover = zip(four_rows[::2], four_rows[1::2], strict=True)
    pairs = dict.fromkeys(a + b for a, b in cover)
    pairs.update(dict.fromkeys(a + b for a, b in product(wide, repeat=2) if a != b))
    return "".join(list(pairs)[: 1 << (n - 3)])
