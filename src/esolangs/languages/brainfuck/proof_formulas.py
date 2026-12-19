"""Exact source size of the brainfuck generator."""

from esolangs.languages.brainfuck.lookup import suffix_bits


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the full prefix, pair codes of both polarities and the decoder."""
    if n <= 3:
        return {"F": (109, 186, 286)[n - 1]}
    if n == 4:  # Too few pairs to balance the polarities: 3 under the formula.
        return {"F": 374}
    k = suffix_bits(n)
    rows = 1 << n
    return {"F": 7 * rows // 4 + 15 * (rows >> k) + 54 * n - 3 * k + (2 << k) + 71}


def word_terms(n: int, _: str) -> dict[str, int]:
    """Return the suffix bits and the word length they address."""
    k = suffix_bits(n)
    return {"K": k, "W": 1 << k}
