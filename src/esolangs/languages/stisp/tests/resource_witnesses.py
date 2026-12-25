"""Named witnesses for the generated resource bounds."""

from random import Random


def resource_tables(n: int) -> tuple[str, ...]:
    """Return a random table: from five inputs its list of atoms is the state."""
    return (f"{Random(766).getrandbits(1 << n):0{1 << n}b}",)
