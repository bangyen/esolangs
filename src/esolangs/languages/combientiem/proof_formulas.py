"""Maximum distinct nonconstant subtables that the generator can name."""

import sys
import unicodedata
from functools import cache

from esolangs.languages.combientiem.generator import _RESERVED


@cache
def _name_capacity() -> int:
    # Printable non-space letters exclude all separator and Other categories.
    return (
        sum(
            c.isprintable() and not c.isspace() and not unicodedata.combining(c)
            for c in map(chr, range(0x21, sys.maxunicode + 1))
            if c not in _RESERVED
        )
        - 6
    )  # Both output leaves, both macros and the closer pair need names.


def layer_caps(n: int) -> list[int]:
    """Bound each layer by its positions and its distinct nonconstant masks."""
    caps = []
    masks = 4
    for height in range(1, n + 1):
        positions = 1 << (n - height)
        caps.append(min(positions, masks - 2))
        masks = min(masks * masks, positions + 2)
    return caps[::-1]


def node_terms(n: int, _: str) -> dict[str, int]:
    """Count the most internal nodes in any emitted program of arity n."""
    return {"C": min(sum(layer_caps(n)), _name_capacity())}
