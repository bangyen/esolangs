"""Collatz Multiverse source-size terms and attaining tables."""

import math
import random
import re
from collections import Counter
from fractions import Fraction
from functools import cache

from esolangs.generation.lookup import packed_cells
from esolangs.languages.collatz_multiverse.generator import (
    _cm_chunk_table,
    _cm_constants,
    _cm_emit_address,
)

#: Proved worst sizes at n = 5..10; language.toml cites each certificate.
_PROVED = {5: 2082, 6: 3412, 7: 4126, 8: 5238, 9: 7427, 10: 11685}


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price four-row lookup overhead, the proved n = 5..10 maxima P, and the
    upper bound G from thirteen inputs."""
    proved = _PROVED.get(n, 0)
    needed = {48, *range(4, 61, 4), *(1 << j for j in range(n - 2))}
    lines = _cm_constants(needed)
    _cm_emit_address(lines, n, list(range(n)), n - 2, 1)
    overhead = len("\n".join(lines))
    return {"F": overhead, "G": _chunk_race(n) if n >= 13 else 0, "P": proved}


@cache
def _chunk_race(n: int) -> int:
    """Bound the shorter polarity of the eight-bit chunk table.

    Only names vary: every byte takes a line, every constant's name one
    character or two, and the 45 most used take one.  Those 45 occur at least
    as often as any weighting of total 45 and at most 1 each.  Weigh the
    constants the decoder repeats fully and the rest of 1..127 evenly: a byte
    or its complement is at most 127, so each cell counts in one polarity,
    and the two lengths average to a bound.  A byte of 0 or 255 saves more on
    its empty line than it adds.
    """
    cells = 1 << (n - 3)
    words = [f"{byte:08b}" for byte in range(1, 255)]
    table = "".join(words[i % 254] for i in range(cells))
    lengths, uses = Fraction(0), Counter[int]()
    for invert in (False, True):
        program = _cm_chunk_table(table, n, list(range(n)), invert=invert)
        names = re.findall(r"\bk(\d+)\b", program)
        lengths += len(program) - sum(map(len, names)) + len(names)
        uses.update(map(int, names))
    # The cells' own share of those uses: every byte once a polarity.
    for i in range(cells):
        code = ord(packed_cells(words[i % 254], 8)[0])
        uses.subtract((code, 255 - code))
    ranked = sorted(range(1, 128), key=lambda value: -uses[value])
    least = max(
        sum(uses[value] for value in ranked[:full])
        + Fraction(45 - full, 127 - full)
        * (sum(uses[value] for value in ranked[full:]) + cells)
        for full in range(45)
    )
    return math.floor((lengths - least) / 2)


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
