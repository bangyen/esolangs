"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import asymmetric


# Symmetric tables count set inputs, so the positional maxima need
# asymmetric witnesses: parity, zero, one and AND with row 1 flipped.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return asymmetric(n) + ((_two_points(n),) if n == 8 else ())


def _two_points(n: int) -> str:
    """Ones at rows T/4 and T-1 only: blocks 0d0d, the widest folded literal.

    Row T-1 makes the literal T bits wide; the zero blocks fold it to 45
    instructions, so the PC reaches 7 bits at n=8 while the last call's
    return address stays at 6.
    """
    size = 1 << n
    return "".join("1" if row in (size // 4, size - 1) else "0" for row in range(size))
