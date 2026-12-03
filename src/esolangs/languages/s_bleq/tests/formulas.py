"""Worst-case source size of the public subtract-and-branch generator."""

from tests.proofs._packed_subtract import bit_chars, packed_chars


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Full-support bit table through 10 inputs, then the packed decoder."""
    return {
        "A": bit_chars(n, direct=False) if n <= 10 else packed_chars(n, direct=False)
    }
