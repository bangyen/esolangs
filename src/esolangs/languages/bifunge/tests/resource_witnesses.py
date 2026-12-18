"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import asymmetric

# The pre-chunk n=10 maximum, a diagram: widths 1,2,4,8,16,30,30,30,16,4,2 and a walk
# through slots 0,1,3,7,15,29,14,29,1,3,0 built level by level in
# first-appearance order (617 steps).
_TEN = (
    "00088009411800100008a009e1193910ff7ff7ffef3727af2802a289e5072788"
    "fff77ff63ee63eef0a828aa0fee7e7ec0080080018c8c4d4df77ddfff5053b03"
    "ffff7fffbfff3fffffdfdfff5fde3efffffff7766afe227fdfddf57642dc387b"
    "000000000000c000d57555560020c00308008089cd8d05d4f7dfff56f8512127"
)


# Symmetric tables count set inputs, so the positional maxima need
# asymmetric witnesses: parity, zero, one and AND with row 1 flipped.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n == 10:
        return (*asymmetric(n), format(int(_TEN, 16), "01024b"))
    if n == 11:
        # A dense table's wide diagram loses the area race; it ships the
        # chunk route (932 steps).
        return (*asymmetric(n), _dense(n))
    if n <= 4:
        # A single one in the last row attains the exhaustive area maximum.
        return (*asymmetric(n), "0" * ((1 << n) - 1) + "1")
    return asymmetric(n)


def _dense(n: int) -> str:
    """Bit 13 of a multiplicative hash of the row: dense, no long runs."""
    return "".join(str((r * 0x9E3779B1 >> 13) & 1) for r in range(1 << n))
