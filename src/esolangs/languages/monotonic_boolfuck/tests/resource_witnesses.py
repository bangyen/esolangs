"""Named witnesses for Monotonic Boolfuck workspace."""

from tests.support.witness_tables import mod3_narrow, parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Provide the inverted final pair on the root-zero witness row.

    Inverted parity is symmetric, so from n=3 it may count; the copy with
    row 1 flipped keeps the root-zero row on a tree.
    """
    inverted = parity(n).translate(str.maketrans("01", "10"))
    flipped = inverted[0] + ("1" if inverted[1] == "0" else "0") + inverted[2:]
    # The size witness: parity one row off in a 01 pair, never symmetric.
    plain = parity(n)
    row = (1 << n) - (2 if n % 2 else 3)
    worst = plain[:row] + ("1" if plain[row] == "0" else "0") + plain[row + 1 :]
    counted = "".join("0" if row.bit_count() == n - 1 else "1" for row in range(1 << n))
    return inverted, flipped, worst, counted, mod3_narrow(n)
