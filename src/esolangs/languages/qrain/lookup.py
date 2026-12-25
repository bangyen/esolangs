"""A prefix writes one word of digits onto the tape; suffix inputs address them.

A digit is two rows that differ in the last input but one, as 0 to 3 ``+`` on a
cell, so its queue is a 1 and 0s.  ``+-`` drops the 1; a second one, where that
input is 1, takes a 0 off if there is one; then ``++--`` leaves a 1 in front iff
one or two 0s were left.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.one_way import one_way_tree

_ONE_ARM = ",>+<[->->"
_ZERO_ARM = "]>[->"
#: The digit of the two rows' answers.
_DIGIT = {"00": 0, "10": 1, "11": 2, "01": 3}


def suffix_bits(n: int) -> int:
    """Fit a power-of-two word of at most 12n cells; no prefix below n=4.

    Two prefix bits from n=6: one costs 3 points of size there and 8 at n=7
    ([ablations.one_way_words]).
    """
    if n < 4:
        return n
    return min(n - (1 if n < 6 else 2), (3 * n).bit_length() + 2)


def _cell(digit: int, k: int) -> int:
    # Two digits follow each scratch queue. Each address bit also advances one
    # group unconditionally so the next read has a fresh queue.
    return 3 * (k - 2 + digit // 2) + 1 + digit % 2


def _decoder(k: int, gaps: list[int]) -> str:
    """Address two digits, turn each into an answer, print one and the ASCII tail."""
    n = len(gaps) - 1
    head = ""
    for bit in reversed(range(k - 2)):
        head += ",--------" * gaps[n - 3 - bit]
        head += ",[" + ">" * (3 << bit) + "]>>>"
    # The last byte is at offset 0, the two answers at -2 and -1, the result bit
    # at 3 and the zero-arm guard at 6.  An answer may have more 1s behind it:
    # ``-+`` sets the result whatever it was.
    return (
        head
        + ",--------" * gaps[n - 2]
        + ",[->+->+-<<]>+-++-->+-++-->"
        + ",--------" * gaps[n - 1]
        + ",>>>++->>>+<<<<<<"
        + "[->>>>>>-<<<<<<<[->>>>-+<<<<]>]"
        + ">>>>>>[-<<<<<<-<<[->>>>>-+<<<<<]>>>>>>>>]"
        + "," * gaps[n]
        + "<<<.<<<."
    )


def _tour(table: str, n: int, k: int, gaps: list[int]) -> str:
    """Write the prefix's word, a digit a cell, and return to it.

    The word is walked back once, not once a word ([ablations.one_way_words]).
    """
    forks, width = n - k, 1 << k
    base = 2 * forks
    words = [
        [
            _DIGIT[table[row] + table[row + 2]]
            for group in range(at, at + width, 4)
            for row in (group, group + 1)
        ]
        for at in range(0, len(table), width)
    ]
    filled = max(at for word in words for at, digit in enumerate(word) if digit)
    # With no fork nothing is tested, so the walk stops on the last digit.
    end = base + _cell(filled, k) + (forks > 0)

    def leaf(index: int) -> str:
        pos = 0
        out: list[str] = []
        for i, digit in enumerate(words[index]):
            if digit:
                dest = _cell(i, k)
                out.extend((">" * (dest - pos), "+" * digit))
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
