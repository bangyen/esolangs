"""Named witnesses for the generated resource bounds."""

from itertools import product
from random import Random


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
