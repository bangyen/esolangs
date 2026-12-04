"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity as _parity

# Symmetric profiles (output by set count) whose let-bound program takes the
# most rewrites and workspace over every symmetric table.
_SLOWEST_COUNTED = {6: ("1010101",), 7: ("11011011",)}


# Equal halves under parity: the root reads its bit through W.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = (_parity(n - 1) * 2,) if n >= 2 else ()
    if n >= 2:
        # Parity with row 1 flipped: not symmetric, still no equal halves.
        flipped = _parity(n)
        tables += (flipped[0] + "10"[int(flipped[1])] + flipped[2:],)
    counted = tuple(
        "".join(profile[row.bit_count()] for row in range(1 << n))
        for profile in _SLOWEST_COUNTED.get(n, ())
    )
    return tables + counted
