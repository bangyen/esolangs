"""Router lengths and numbered tape payload bounds."""

from esolangs.languages.backstroke.generator import (
    _block_route,
    _text_length,
)


def _blocks(n: int) -> int:
    """Return the shortest block route reading all ``n`` inputs.

    Its instructions' lengths do not depend on the table.  Reading fewer
    inputs never lengthens it (checked through n = 22 in the tests).
    """
    lengths = []
    w = 1
    while w + w.bit_length() - 1 <= n:
        lengths.append(_text_length(_block_route("", n, list(range(n)), w)))
        w *= 2
    return min(lengths)
