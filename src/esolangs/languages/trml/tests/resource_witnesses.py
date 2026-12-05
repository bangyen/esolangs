"""Trml witnesses for the exact source and workspace bounds."""

from tests.proofs._witnesses import _seeded


def resource_tables(n: int) -> tuple[str, ...]:
    """Split every adjacent pair and disperse the pair orientations."""
    if n < 6:
        return ()
    upper = _seeded(n - 1, 1)
    return ("".join("01" if bit == "0" else "10" for bit in upper),)
