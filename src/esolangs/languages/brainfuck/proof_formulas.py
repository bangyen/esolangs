"""Exact source size of the brainfuck generator."""

from esolangs.languages.brainfuck.lookup import suffix_bits


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the full prefix, balanced pair literals and joint decoder cost."""
    if n <= 3:
        return {"F": (109, 186, 286)[n - 1]}
    k = suffix_bits(n)
    rows = 1 << n
    return {"F": 11 * rows // 4 + 16 * (rows >> k) + 55 * n - 4 * k + (1 << k) + 66}
