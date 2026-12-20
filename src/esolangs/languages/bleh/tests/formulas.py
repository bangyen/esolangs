"""The packed source price and the table that reaches it."""

from __future__ import annotations

from esolangs.generation.decision import saturated_residual_levels
from esolangs.languages.bleh.packed import packed_size


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the packed candidate from five inputs."""
    return {"P": packed_size(n) if n >= 5 else 0}


def workspace_witness(n: int) -> str:
    """Return a table whose saturated subtables and their parents are distinct."""
    if n < 3:
        return "1" * ((1 << n) - 2) + "01"
    width = 1 << saturated_residual_levels(n)
    words = 1 << width
    pairs = (1 << n) // (2 * width)
    # Discover the nonconstant words in order, two per parent. Fill spare
    # parents with distinct cyclic offsets, reserving the final decreasing pair.
    chunks = list(range(1, words - 1))
    for i in range(pairs - words // 2):
        offset, left = divmod(i, words)
        chunks.extend((left, (left + 2 + offset) % words))
    chunks.extend((words - 1, words - 2))
    return "".join(f"{word:0{width}b}" for word in chunks)
