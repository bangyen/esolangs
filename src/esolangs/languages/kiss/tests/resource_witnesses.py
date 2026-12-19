"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import on_inputs
from tests.support.witness_tables import parity as _parity

#: Used inputs whose parity needs the longest program: an ignored input's
#: lookup level costs more than the entries it saves.
_LONGEST = {6: (0, 1, 2, 3), 7: (0, 1, 2, 4)}

# Symmetric profiles (output by set count) whose let-bound program takes the
# most rewrites, then the most workspace, over every symmetric table.
_SLOWEST_COUNTED = {
    4: ("10101",),
    5: ("101010",),
    6: ("1101101",),
    7: ("11101011", "11001100"),
}


# Equal halves under parity: the root skip doubles a 3T/2 - 1 term.
def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    tables = (_parity(n - 1) * 2,) if n >= 2 else ()
    if n >= 2:
        # Parity with row 1 flipped: not symmetric, still no equal halves.
        flipped = _parity(n)
        tables += (flipped[0] + "10"[int(flipped[1])] + flipped[2:],)
    if n in _LONGEST:
        tables += (on_inputs(_parity(4), _LONGEST[n], n),)
    if n >= 8:
        tables += ("".join("001"[row.bit_count() % 3] for row in range(1 << n)),)
    if 11 <= n <= 13:
        tables += ("0" + "1" * ((1 << n) - 1),)
    counted = tuple(
        "".join(profile[row.bit_count()] for row in range(1 << n))
        for profile in _SLOWEST_COUNTED.get(n, ())
    )
    return tables + counted
