"""A prefix writes one answer word onto the tape; suffix inputs address its cells."""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.one_way import one_way_tree

_ONE_ARM = ",>+<[->->"
_ZERO_ARM = "]>[->"


def suffix_bits(n: int) -> int:
    """Fit a power-of-two word of at most 12n cells; no prefix below n=4.

    Two prefix bits from n=6: one costs 3 points of size there and 8 at n=7
    ([ablations.one_way_words]).
    """
    if n < 4:
        return n
    return min(n - (1 if n < 6 else 2), (3 * n).bit_length() + 1)


def _cell(row: int, k: int) -> int:
    # Two answer cells follow each scratch queue. Each address bit also
    # advances one group unconditionally so the next read has a fresh queue.
    return 3 * (k - 1 + row // 2) + 1 + row % 2


def _decoder(k: int, gaps: list[int]) -> str:
    """Address a pair, read the last bit, then print the answer and ASCII tail."""
    n = len(gaps) - 1
    head = ""
    for bit in reversed(range(k - 1)):
        head += ",--------" * gaps[n - 2 - bit]
        head += ",[" + ">" * (3 << bit) + "]>>>"
    # Offsets 0, 1, 2, 3 and 6 hold the last byte, its two possible
    # answer flags, the result bit and the zero-arm guard respectively.
    return (
        head
        + ",--------" * gaps[n - 1]
        + ",>>>++->>>+<<<<<<"
        + "[->>>>>>-<<<<[->+-<]<<]"
        + ">>>>>>[-<<<<<<->[->>+-<<]>>>>>]"
        + "," * gaps[n]
        + "<<<.<<<."
    )


def _tour(table: str, n: int, k: int, gaps: list[int]) -> str:
    """Write the prefix's word as a flag on every 1 and return to it.

    The word is walked back once, not once a word ([ablations.one_way_words]).
    """
    forks, width = n - k, 1 << k
    base = 2 * forks
    words = [table[i : i + width] for i in range(0, len(table), width)]
    # With no fork nothing is tested, so the walk stops on the last flag.
    end = base + _cell(max(word.rfind("1") for word in words), k) + (forks > 0)

    def leaf(index: int) -> str:
        pos = 0
        out: list[str] = []
        for i, bit in enumerate(words[index]):
            if bit == "1":
                dest = _cell(i, k)
                out.extend((">" * (dest - pos), "+"))
                pos = dest
        out.append(">" * (end - base - pos))
        return "".join(out)

    tree = one_way_tree(
        table,
        forks,
        leaf,
        one=_ONE_ARM,
        zero=_ZERO_ARM,
        fold=",>>",
        leads=[",--------" * gap for gap in gaps[:forks]],
    )
    return tree + "<" * (end + forks - base)


def word_lookup(table: str, kept: Sequence[int], n: int) -> str:
    """Look up ``table``, given over the ``kept`` ones of ``n`` inputs."""
    gaps = [b - a - 1 for a, b in pairwise([-1, *kept, n])]
    k = suffix_bits(len(kept))
    return _tour(table, len(kept), k, gaps) + _decoder(k, gaps)
