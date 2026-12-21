"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity as _parity

# Half the rows set, so table and complement tie: T/2 + 1 ones under a
# clear top bit (n even), or T/2 ones under a "10" top digit (n odd).  From
# n=4 the last table is the longest found, exhaustive at n=4 only.
_LONGEST = {
    4: "1010101010101001",
    5: "01111001011101001111101010101101",
    6: "1100001110100101101000010011101101110110100100111110110111110001",
}


def resource_tables(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (
        "1" + _parity(n)[1:],
        "1" * (2 ** (n - 1) + 1) + "0" * (2 ** (n - 1) - 1),
        "1" * (2 ** (n - 1) - 1) + "0" * 2 ** (n - 1) + "1",
        *([_LONGEST[n]] if n in _LONGEST else []),
    )
