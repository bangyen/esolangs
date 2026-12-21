"""Worst-case source size of the public subtract-and-branch generator."""

from tests.proofs._packed_subtract import bit_chars, packed_chars, pair_chars


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Full support: bits through 10 inputs, then packed chunks; pairs race both."""
    table = bit_chars(n, direct=False) if n <= 10 else packed_chars(n, direct=False)
    return {"A": min(table, pair_chars(n, direct=False)) if n >= 2 else table}
