"""A prefix writes one word of digits onto the tape; suffix inputs address them.

A digit is two rows that differ in the last input, as 0 to 3 ``+`` on a cell, so
its queue is a 1 and 0s.  The word is written last row first and its cells
are next to each other.  The reads start right of it and go left, each on a cell
of its own; a 1 also moves left past the half of the word it rules out, whose
cells the later reads may clear and use.
"""

from collections.abc import Mapping, Sequence
from itertools import pairwise
from types import MappingProxyType
from typing import NamedTuple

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


class Setup(NamedTuple):
    """A word of four rows a cell: how each cell starts, and how it is read.

    Every cell starts as the queue ``start`` makes from an empty one, and a
    pattern of four answers (row ``ab`` = 00, 01, 10, 11, of the last two
    inputs a and b) is the commands ``book`` gives, which turn that queue into
    one whose front, after ``first + a * a_turns + b * b_turns`` turns (``+-``),
    is the row's answer complemented.  ``-`` acts only on queues that are not
    empty.  ``loop``, where given, makes the start queue from ``1``, for
    :func:`_prefill`'s loop.
    """

    start: str
    loop: str | None
    book: Mapping[str, str]
    first: int
    a_turns: int
    b_turns: int

    def queue(self, ops: str) -> str:
        """Return the queue ``start`` then ``ops`` leave, ``0`` and ``1`` its bits."""
        queue = ""
        for op in self.start + ops:
            front = "0" if queue[:1] == "1" else "1"
            queue = queue + front if op == "+" else queue[1:]
        return queue

    @property
    def clear(self) -> str:
        """Empty any queue a cell can hold, never ``-`` on an empty queue.

        ``[-]`` drops the leading 1s, leaving a 0 and at most ``m`` bits, ``m``
        the most any start or ``book`` queue keeps; ``m`` ``+`` add 1s (the
        front stays 0) and ``m`` ``-`` drop as many bits, so only 1s are left
        for a last ``[-]``.
        """
        m = max(len(self.queue(ops).lstrip("1")) for ops in ("", *self.book.values()))
        return f"[-]{'+' * m}{'-' * m}[-]"


#: Every cell first ``+++``, the queue ``100``, read after 3 turns, 4 more on
#: a's 1 and 2 more on b's: 0 to 8 commands a pattern, 49 in all, found once by
#: breadth-first search (notes/size-round-15/qrain/design.py).
HUNDRED = Setup(
    start="+++",
    loop=None,
    book=MappingProxyType(
        {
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
    ),
    first=3,
    a_turns=4,
    b_turns=2,
)
#: Every cell first ``++``, the queue ``10``, read after 3 turns, 2 more on a's
#: 1 and 7 more on b's: 0 to 5 commands a pattern, 43 in all.
#:
#: The start and the turns are a constant searched once
#: (notes/size-round-26/qrain/setup_search.py, pick_setup.py): the start over
#: every 0/1 string of length up to 6 that ``+`` and ``-`` reach from ``1``, the
#: turns over 0..15, each book by breadth-first search to depth 10 on queues of
#: up to 16 bits, ties to the first found, ``+`` before ``-``.  This setup
#: prices least at n=8 (64 cells at the mean path, five clears, the turns and
#: the prefill), as does it with a's and b's turns swapped.
TEN = Setup(
    start="++",
    loop="+",
    book=MappingProxyType(
        {
            "0000": "+-++",
            "0001": "++-",
            "0010": "-+++",
            "0011": "+-",
            "0100": "++-+",
            "0101": "-",
            "0110": "",
            "0111": "-++",
            "1000": "+",
            "1001": "-+",
            "1010": "-+-",
            "1011": "+++",
            "1100": "+++-",
            "1101": "++",
            "1110": "-+++-",
            "1111": "--",
        }
    ),
    first=3,
    a_turns=2,
    b_turns=7,
)


def _prefill(setup: Setup, lead: int, cells: int) -> str:
    """Start the word's ``cells`` cells, right of ``lead`` cells.

    Cell by cell, or where ``setup`` has a loop and it is shorter (from four
    cells on, past a fork) by one: a ``0`` sentinel on the cell before the
    word, a ``1`` on its last cell, and each pass makes the start queue and
    steps left onto a cell ``+`` makes ``1``, until the sentinel, now ``01``,
    ends it and ``--`` empties it.
    """
    one = f"{'>' * (lead + cells - 1)}{f'{setup.start}<' * (cells - 1)}{setup.start}"
    one += "<" * lead
    if setup.loop is None or not lead:
        return one
    loop = f"{'>' * (lead - 1)}++-{'>' * cells}+[{setup.loop}<+]--{'<' * (lead - 1)}"
    return min(one, loop, key=len)


def quad_lookup(
    table: str, kept: Sequence[int], n: int, k: int, setup: Setup = TEN
) -> str:
    """Look up ``table`` by a word of four rows a cell over the last ``k`` inputs.

    The prefix forks over the first ``len(kept) - k`` kept inputs as in
    :func:`word_lookup`; the next ``k - 2`` halve the word as there, clearing
    dead cells with ``setup.clear``.  Input a's 1 turns its cell, and input
    b's 1 on a neighbour flag, before the first turns read the answer.
    """
    skips = [",--------" * (b - a - 1) for a, b in pairwise([-1, *kept, n])]
    bits = k - 2
    forks, cells = len(kept) - k, 1 << bits
    words = [
        {
            cells - 1 - at: setup.book[table[w + 4 * at : w + 4 * at + 4]]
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
    ahead = cells + bits + 2 - end - forks
    code = _prefill(setup, lead, cells) + tree + ">" * ahead + "<" * -ahead
    empty = setup.clear
    for bit in reversed(range(bits)):
        clear = "" if bit == bits - 1 else empty
        code += f"{clear}{skips[len(kept) - 3 - bit]},[{'<' * (1 << bit)}[-]]<"
    code += "" if bits == 0 else empty
    code += f"{skips[-3]},[-<<<{_TURN * setup.a_turns}>>>]<"
    code += f"{empty}<{empty}+>{skips[-2]},[<->-<<{_TURN * setup.b_turns}>>]"
    code += f"<[->-<]+<{_TURN * setup.first}[[-]>-++-<]>.>"
    return f"{code}{',' * (n - 1 - kept[-1])}."
