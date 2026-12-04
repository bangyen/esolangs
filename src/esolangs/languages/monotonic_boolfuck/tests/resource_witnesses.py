"""Named witnesses for Monotonic Boolfuck workspace."""

from tests.support.witness_tables import parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Provide the inverted final pair on the root-zero witness row.

    Inverted parity is symmetric, so from n=3 it may count; the copy with
    row 1 flipped keeps the root-zero row on a tree.
    """
    inverted = parity(n).translate(str.maketrans("01", "10"))
    flipped = inverted[0] + ("1" if inverted[1] == "0" else "0") + inverted[2:]
    return inverted, flipped
