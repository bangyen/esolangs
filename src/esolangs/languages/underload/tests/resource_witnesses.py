"""Named witnesses for the generated resource bounds."""

import random

#: Size maxima at n = 1..5: nearly alternating, so the drop list holds
#: T - 1 changes until the tree undercuts it; at n = 5 the coded entries tie.
_SIZE = (
    "10",
    "1101",
    "11010101",
    "1010110101010101",
    "01001110011101010100011101000101",
)
#: Tables that still ship one answer an entry, the longest runs of commands
#: there: at n = 8 behind an ignored input.
_SIX = "1111111001111111111000000111111111100000011111111110000001111111"
_SEVEN = (
    "1111111000000111111111100000000111100000011111111110000001111111"
    "1110000001111111011111111110000001110000011111111110000001111111"
)
_ONE_AN_ENTRY = {6: _SIX, 7: _SEVEN, 8: _SEVEN * 2}


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    if n <= 5:
        return (_SIZE[n - 1],)
    # Three-command codes, none beside itself, then the slowest code.
    rng = random.Random(n)
    entries = ["0100"]
    while len(entries) < (1 << n) // 4:
        entries.append(rng.choice([x for x in _LONG if x != entries[-1]]))
    dense = "".join(entries)
    slow = _ONE_AN_ENTRY.get(n, dense[:-4] + "0001")
    return (dense, slow)


_LONG = ("0100", "0111", "1110")
