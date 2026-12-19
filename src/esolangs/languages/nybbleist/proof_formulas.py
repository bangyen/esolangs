"""Terms of a table that needs every input and splits nowhere."""

from esolangs.languages.nybbleist.generator import jump_width, lookup_length


def jump_terms(n: int, _source: str) -> dict[str, int]:
    """Return J inputs naming a block of H pushes."""
    jump = jump_width(n) if n > 1 else 0
    return {"J": jump, "H": 1 << max(n - 2 - jump, 0)}


def size_terms(n: int, source: str) -> dict[str, int]:
    """Return H and K, the characters outside the pushes and their removal."""
    half = jump_terms(n, source)["H"]
    if n < 2:
        return {"H": half, "K": 0}
    return {"H": half, "K": lookup_length(n) - (1 << n) // 4 - 2 * half}
