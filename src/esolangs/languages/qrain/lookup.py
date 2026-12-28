"""A prefix writes one word of digits onto the tape; suffix inputs address them.

A digit is two rows that differ in the last input, as 0 to 3 ``+`` on a cell, so
its queue is a 1 and 0s.  The word is written last row first and its cells
are next to each other.  The reads start right of it and go left, each on a cell
of its own; a 1 also moves left past the half of the word it rules out, whose
cells the later reads may clear and use.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.one_way import one_way_tree

_ONE_ARM = ",>+<[->->"
_ZERO_ARM = "]>[->"
#: The digit of the two rows' answers.
_DIGIT = {"00": 0, "01": 1, "10": 2, "11": 3}
#: Turn a queue one place, its front bit going behind inverted; an empty one stays.
#: Digit ``d`` is a 1 and 0s, ``d`` bits in all.
_TURN = "+-"
#: Empty a digit's queue.  The loop drops each 1 and turns the rest, which leaves
#: nothing or, of a 3, ``01``; one more turn makes that ``11``.
_CLEAR = f"[-{_TURN}]{_TURN}[-]"
#: A digit to its first row's answer, complemented; after ``_SECOND``, to its second
#: row's.  Turned twice, 0 to 3 are empty, ``1``, ``01`` and ``001``, and three times
#: empty, ``0``, ``11`` and ``011``: ``[-]`` empties the queues of 1s alone, and the
#: ``+`` puts a 1 at the front of those.
_FIRST = f"{2 * _TURN}[-]+"
_SECOND = _TURN
#: At a digit, its clear neighbour and the last input's clear cell: a flag on
#: the neighbour says the input was 0, and either way ends with the byte's low
#: bit gone.  The neighbour then takes the answer, ahead of the byte's tail.
_READ_LAST = f",[<->-<<{_SECOND}>>]<[->-<]+<{_FIRST}[->-++-<]>.>"


def suffix_bits(n: int) -> int:
    """Fit a word of at most 12n cells.

    Twice that saves 1% on random n=12, but the tape then outgrows its class to n=11.

    Two prefix bits from n=8, one below: each a point or less from the best.
    """
    return min(n - (1 if n < 8 else 2), (3 * n).bit_length() + 2)


def word_lookup(table: str, kept: Sequence[int], n: int) -> str:
    """Look up ``table``, given over the ``kept`` ones of ``n`` inputs."""
    skips = [",--------" * (b - a - 1) for a, b in pairwise([-1, *kept, n])]
    k = suffix_bits(len(kept))
    forks, cells = len(kept) - k, 1 << (k - 1)
    base = 2 * forks
    words = [
        [_DIGIT[table[at - 2 : at]] for at in range(end, end - 2 * cells, -2)]
        for end in range(2 * cells, len(table) + 1, 2 * cells)
    ]
    # With no fork nothing is tested, so the walk stops on the last digit.
    filled = max(at for word in words for at, digit in enumerate(word) if digit)
    end = base + filled + (forks > 0)

    def leaf(index: int) -> str:
        out, pos = "", 0
        for at, digit in enumerate(words[index], base):
            if digit:
                out += ">" * (at - pos) + "+" * digit
                pos = at
        return out + ">" * (end - pos)

    tree = one_way_tree(
        table,
        forks,
        leaf,
        one=_ONE_ARM,
        zero=_ZERO_ARM,
        fold=",>>",
        leads=skips[:forks],
    )
    # The last read is two cells right of its digit, each one before a cell more.
    ahead = base + cells + k - end - forks
    code = tree + ">" * ahead + "<" * -ahead
    for bit in reversed(range(k - 1)):
        code += f"{skips[len(kept) - 2 - bit]},[{'<' * (1 << bit)}[-]]<{_CLEAR}"
    # Later inputs fill the byte's tail, past the eight bits that print.
    return f"{code}<{_CLEAR}+>{skips[-2]}{_READ_LAST}{',' * (n - 1 - kept[-1])}."


#: Four rows a cell: every cell starts as the queue ``100`` (``+++``), from which
#: ``+`` and ``-`` reach many queues in few commands.  A cell's rows are those of
#: the last two inputs (a, b), and its row is the front after ``3 + 4a + 2b`` turns,
#: complemented.  Each pattern of four answers (row ``ab`` = 00, 01, 10, 11) to
#: the commands that turn ``100`` into a queue reading it: a constant, found once
#: by breadth-first search (notes/size-round-15/qrain/design.py).  ``-`` acts
#: only on queues that are not empty.
_QUAD = {
    "0000": "--",
    "0001": "+-++",
    "0010": "+-",
    "0011": "+-+",
    "0100": "-++-",
    "0101": "-",
    "0110": "-+",
    "0111": "-+++++--",
    "1000": "+++-",
    "1001": "+",
    "1010": "-+-",
    "1011": "",
    "1100": "++",
    "1101": "-+++--",
    "1110": "++++",
    "1111": "---",
}
#: Turns before the first row, and the turns input a and b add on a 1.
_FIRST_TURNS, _A_TURNS, _B_TURNS = 3, 4, 2
#: Empty any queue a cell can hold (every ``_QUAD`` value and the empty one),
#: never ``-`` on an empty queue: found once
#: (notes/size-round-15/qrain/clear_search.py).
_QUAD_CLEAR = "[-]++++++------[-]"


def quad_lookup(table: str, kept: Sequence[int], n: int, k: int) -> str:
    """Look up ``table`` by a word of four rows a cell over the last ``k`` inputs.

    The prefix forks over the first ``len(kept) - k`` kept inputs as in
    :func:`word_lookup`; the next ``k - 2`` halve the word as there, clearing
    dead cells with ``_QUAD_CLEAR``.  Input a's 1 turns its cell 4 times,
    input b's 1 twice more on a neighbour flag, before 3 turns read the answer.
    """
    skips = [",--------" * (b - a - 1) for a, b in pairwise([-1, *kept, n])]
    bits = k - 2
    forks, cells = len(kept) - k, 1 << bits
    words = [
        {
            cells - 1 - at: _QUAD[table[w + 4 * at : w + 4 * at + 4]]
            for at in range(cells)
        }
        for w in range(0, len(table), 4 * cells)
    ]
    # Every cell is prefilled, so a fork's arms end past the whole word.
    filled = max((at for word in words for at, ops in word.items() if ops), default=0)
    end = cells if forks else filled

    def leaf(index: int) -> str:
        out, pos = "", 0
        for at in sorted(words[index]):
            if ops := words[index][at]:
                out += ">" * (at - pos) + ops
                pos = at
        return out + ">" * (end - pos)

    tree = one_way_tree(
        table,
        forks,
        leaf,
        one=_ONE_ARM,
        zero=_ZERO_ARM,
        fold=",>>",
        leads=skips[:forks],
    )
    lead = 2 * forks
    prefill = ">" * (lead + cells - 1) + "+++<" * (cells - 1) + "+++" + "<" * lead
    ahead = cells + bits + 2 - end - forks
    code = prefill + tree + ">" * ahead + "<" * -ahead
    for bit in reversed(range(bits)):
        clear = "" if bit == bits - 1 else _QUAD_CLEAR
        code += f"{clear}{skips[len(kept) - 3 - bit]},[{'<' * (1 << bit)}[-]]<"
    code += "" if bits == 0 else _QUAD_CLEAR
    code += f"{skips[-3]},[-<<<{_TURN * _A_TURNS}>>>]<"
    code += f"{_QUAD_CLEAR}<{_QUAD_CLEAR}+>{skips[-2]},[<->-<<{_TURN * _B_TURNS}>>]"
    code += f"<[->-<]+<{_TURN * _FIRST_TURNS}[[-]>-++-<]>.>"
    return f"{code}{',' * (n - 1 - kept[-1])}."
