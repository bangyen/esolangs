"""Collatz Multiverse source-size terms and attaining tables."""

import random

from esolangs.languages.collatz_multiverse.generator import (
    _cm_constants,
    _cm_emit_address,
)

#: Proved worst sizes at n = 5..10; language.toml cites each certificate.
_PROVED = {5: 2082, 6: 3412, 7: 4126, 8: 5238, 9: 7427, 10: 11685}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price four-row lookup overhead, the proved n = 5..10 maxima P, and the
    upper bound G from thirteen inputs."""
    proved = _PROVED.get(n, 0)
    if n >= 16:
        return {"F": 0, "G": 256 << n, "P": proved}
    needed = {48, *range(4, 61, 4), *(1 << j for j in range(n - 2))}
    lines = _cm_constants(needed)
    _cm_emit_address(lines, n, list(range(n)), n - 2, 1)
    overhead = len("\n".join(lines))
    return {"F": overhead, "G": (33 << (n - 2)) + overhead + 112, "P": proved}


def size_witness(n: int) -> str:
    """Return an attaining table from nine inputs onward."""
    assert n >= 9
    if n <= 12:
        counts = (6, 9, 9, 6, 7, 9, 10, 6, 10, 6, 8, 8, 8, 8, 10, 8)
        extra = (1 << (n - 6)) - 8
        table = "".join(
            f"{mask:04b}"[::-1] * (count + extra) for mask, count in enumerate(counts)
        )
        if n == 12:
            # Its sorted cells repeat whole subtables, which the shared route
            # takes; this fixed shuffle keeps the address weights out of
            # array pads and leaves the packed lookup shorter.
            cells = [table[i : i + 4] for i in range(0, len(table), 4)]
            random.Random(4).shuffle(cells)
            table = "".join(cells)
        return table
    rare = (0, 0, 8, 9, 9, 10, 11, 12, 13, 13, 15)
    table = "".join(f"{mask:04b}"[::-1] for mask in rare)
    return table + "0111" * ((1 << (n - 2)) - len(rare))
