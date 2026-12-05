"""Named witnesses for Monotonic Boolfuck resources."""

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
    witnesses = (inverted, flipped, worst, counted, mod3_narrow(n))
    if n == 6:
        patches = ((0, "0010"), (len(plain) // 2, "1011"))
    elif n == 7:
        # Cluster two defects early to put the shared indices at higher cost.
        patches = ((0, "0010"), (len(plain) // 8, "1110"), (len(plain) // 4, "1011"))
    elif n == 8:
        quarter = len(plain) // 4
        patches = (
            (0, "0010"),
            (quarter, "1110"),
            (2 * quarter, "1011"),
            (3 * quarter, "1000"),
            (quarter // 2, "0010"),
        )
    else:
        return witnesses
    table = list(plain)
    for offset, tile in patches:
        table[offset : offset + len(tile)] = tile
    return (*witnesses, "".join(table))
