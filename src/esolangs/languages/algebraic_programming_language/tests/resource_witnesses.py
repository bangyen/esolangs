"""Named witnesses for the generated resource bounds."""

from random import Random

from tests.proofs.deep.execution import _dense
from tests.support.witness_tables import parity as _parity


def resource_corpus(n: int) -> tuple[str, ...] | None:
    """Return the named corpus when the general sweep is unnecessary."""
    width = 1 << n
    if n >= 8:
        # Lower arities sweep the full corpus; retain shared, dense and inline
        # program shapes for the larger frame/serial bounds.
        return (_parity(n), _dense(n), "0" * width, "1" * width, *resource_tables(n))
    return None


def resource_tables(n: int) -> tuple[str, ...]:
    """Reach the exhaustive source-size maxima."""
    size = ("10", "1001", "11101001", "1110100101100001")
    if n <= len(size):
        return (size[n - 1], *(("00101110",) if n == 3 else ()))
    if n <= 7:
        return (format(Random(1847).getrandbits(1 << n), f"0{1 << n}b"),)
    width = 8
    blocks = (1 << n) // width
    while blocks // 2 > (1 << (width - 2)) * ((1 << (width - 2)) - 1):
        width *= 2
        blocks //= 2
    count = min(1 << (width - 2), blocks // 2)

    def mask(index: int) -> str:
        return f"0{index % count:0{width - 2}b}1"

    # Each side is uniform. Successive cycles use distinct nonzero offsets.
    return ("".join(mask(i) + mask(i + 1 + i // count) for i in range(blocks // 2)),)
