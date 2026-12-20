"""Worst-case source size of the public subtract-and-branch generator."""

from tests.proofs._packed_subtract import bit_chars, packed_chars, pair_chars


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Full support: bits through 9 inputs, then packed chunks; pairs race both."""
    table = bit_chars(n, direct=True) if n <= 9 else packed_chars(n, direct=True)
    return {"A": min(table, pair_chars(n, direct=True)) if n >= 2 else table}
