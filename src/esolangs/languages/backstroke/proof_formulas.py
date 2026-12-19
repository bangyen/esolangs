"""Router lengths and numbered tape payload bounds."""

from itertools import pairwise

from esolangs.languages.backstroke.descriptor import PAIR
from esolangs.languages.backstroke.generator import (
    _block_route,
    _digits,
    _routed,
    _text_length,
)
from esolangs.languages.backstroke.interpreter import _INSTRUCTION

#: Halving's table entries, 0 and 1.
_ENTRIES = ("(0) 1", "(0) 1 2")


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


def size_terms(n: int, _: str) -> dict[str, int]:
    """The shorter of the worst halving route and the block route."""
    return {"S": min(_halving(n), _blocks(n))}


def _halving(n: int) -> int:
    """Price both router permutations, the inputs and all but one long entry."""
    total = 10 * n + 10 * (1 << n) - 3
    for remaining in range(n):
        # The low router is always ``[1 (0)]``: two entries.
        high = 2 + 3 * remaining + (1 << remaining)
        total += 2 + high + 8 + _digits(2) + _digits(high)
    return total


def execution_terms(n: int, source: str) -> dict[str, int]:
    """E: two steps a used input, three an ignored one, then the route's end.

    The end halts on an entry and prints; a block route first crosses its
    block and the two bools it picks.  A constant halts at its first entry.
    """
    texts = _INSTRUCTION.findall(source)
    used = sum(a == "(0) $$$" and b != "(0)" for a, b in pairwise(texts))
    end = (5 if "(0) 2 1" in texts else 2) if used else 0
    return {"E": 3 * n - used + end}


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """W: the tape's IDs, the pointer and two flags, over every fill.

    Instructions only permute the tape, so a fill's IDs, numbered by first
    appearance with ``[(0)]`` 0, cost the same bits throughout.  Halving ends
    on the picked entry; any other layout's pointer stays within its cells.
    """
    texts = _INSTRUCTION.findall(source)
    if set(texts) <= {"(0)", "(0) $$$", *_ENTRIES}:
        # A constant never writes its tape.
        return {"W": max(1, (len(texts) - 1).bit_length()) + 2}
    slots = [at for at, text in enumerate(texts) if text == "(0) $$$"]
    kept = [i for i, at in enumerate(slots) if texts[at + 1] != "(0)"]
    entries = sum(text in _ENTRIES for text in texts)
    best = 0
    for row in range(1 << n):
        bits = [row >> i & 1 for i in reversed(range(n))]
        for at, bit in zip(slots, bits, strict=True):
            texts[at] = f"(0) {PAIR[bit]}"
        ids = {"(0)": 0}
        tape = sum(
            max(1, ids.setdefault(text, len(ids)).bit_length()) for text in texts
        )
        picked = [bits[i] for i in kept]
        far = len(texts) - 1
        if entries == 1 << len(kept):
            far += 1 - entries + int("".join(map(str, picked)), 2)
        elif entries == len(kept) + 1:
            far += 1 - entries + sum(picked)
        best = max(best, tape + far.bit_length() + 2)
    return {"W": best}


def route_sizes(table: str) -> dict[str, int]:
    """The halving route's length; the shortest route ships, so never longer."""
    n = len(table).bit_length() - 1
    return {"halving": _text_length(_routed(table, n, None))}
