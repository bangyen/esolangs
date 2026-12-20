"""Named witnesses for the generated resource bounds."""

from itertools import product

from tests.proofs._witness_builders import _false_tiled


# Six random subtables tiled by 4 random top inputs: the diagram wins and
# stores the full 26 lambdas, the variables' peak.
def _other_witnesses(n: int) -> tuple[str, ...]:
    """Return additional truth tables for the resource ledger."""
    return (_false_tiled(n),) if n >= 9 else ()


def packed_size_witness(n: int) -> str:
    """Use unique 32-bit chunks whose complement always needs ten digits."""
    return "".join(
        f"{(1 << 31) + (512348901 + row * 10472923) % (1 << 30):032b}"
        for row in range(1 << (n - 5))
    )


#: The n = 4 workspace maximum over every table, and the size maximum.
_PEAK = "1110110100011001"
_LONGEST = "1011111011100111"


def resource_tables(n: int) -> tuple[str, ...]:
    """Return attaining tables for the resource ledger."""
    other = _other_witnesses(n)
    if n == 4:
        other = (*other, _PEAK, _LONGEST)
        table = "".join(
            str(
                int(
                    (c == d if b else not (c or d))
                    if a
                    else (c or d if b else c and not d)
                )
            )
            for a, b, c, d in product((False, True), repeat=4)
        )
        return (
            *other,
            table,
        )
    if 5 <= n <= 15:
        return (*other, packed_size_witness(n))
    return other
