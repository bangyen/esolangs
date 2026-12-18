"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import asymmetric
from tests.support.witness_tables import parity as _parity


# The last input ignored: n - 1 essential inputs can outrun all n.  Symmetric
# tables race the counted layout, so asymmetric tables witness the positional
# maxima.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    # Three leading essential inputs: the tall 2D grid leaves m = 3 the
    # largest area at n = 5 and 6.
    three = ("".join(c * (1 << (n - 3)) for c in asymmetric(3)[0]),) if n > 3 else ()
    # n = 2: the exhaustive maxima, 308 cells (0010) and 1384 bits (0001).
    two = ("0010", "0001") if n == 2 else ()
    return ((_parity(n - 1) * 2,) if n >= 3 else ()) + asymmetric(n) + three + two
