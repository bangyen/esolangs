"""Named witnesses for the generated resource bounds."""

from tests.support.witness_tables import parity


def resource_tables(n: int) -> tuple[str, ...]:
    """Return AND and parity: every input is read, and every 1 detours.

    AND's all-ones row ends in the square, the longer of the two loops.
    """
    return "0" * ((1 << n) - 1) + "1", parity(n)
