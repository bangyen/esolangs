"""6-5 Boolean program generator: the pointer walks a strip of the table.

Answers stand on every other cell, and each input, read between them where the
ones before it lead, moves the pointer on by its weight; an input the table
ignores is only read.  A constant table reads them all and prints.  Three programs
race the walk:

- One storing four rows a cell, whose first inputs run to a block's mark
  (:func:`_six_five_packed`); its cells adjacent, written leftward to where it
  starts, race the ones spaced past a home mark, each by two codebooks, and the
  adjacent ones also for the table with its last two inputs negated or swapped and
  its answers complemented.  The decoder brings every cell that answers 1 to one
  value, and the output starts from that cell or the scratch beside it.
- One loop over the inputs, for a table a few states answer (:mod:`.walk`; two
  adjacent ones at n=12: 85 chars, 2026-12-26).
- The same walk along the answers by a weighted sum of the inputs (``a < b`` at
  n=12: 817 chars, 2026-12-26).

Size:
    O(T) worst case, small where few states answer; n=10 parity: 79 chars,
    n=10 and: 70 chars, n=10 random 1847: 899 chars.
"""

import string
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import product

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.six_five.walk import _add, walked
from esolangs.runtime._program import Program

__all__ = ["six_five"]

# ``0..9A..Z`` names 0..35 per the spec; the interpreter's fallthrough
# past ``Z`` is undefined behaviour (``docs/limitations.md``), not a feature.
_LABELS = string.digits + string.ascii_uppercase
_SIX_FIVE_MAX_LABEL = len(_LABELS) - 1

#: A read's 48/49 to 31/32: under ``7n``'s cap of 35 by three tokens.
_SIX_FIVE_HELD = "992"


def six_five(truth_table: str) -> str:
    """Build a 6-5 program for ``truth_table`` (length ``2**n``, MSB first)."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "B" * n + "1" + _six_five_const(ord(bit)) + "A"
    weights, table = input_weights(truth_table, n)
    raced = [
        _six_five_walk(weights, table),
        _six_five_packed(weights, table),
        walked(truth_table, n, _SIX_FIVE_MAX_LABEL, _LABELS),
        *(
            _six_five_walk(summed.weights, summed.outputs)
            for summed in signed_sums(WeightedLookup(weights, table))
        ),
    ]
    return min(filter(None, raced), key=len)


def _six_five_walk(weights: Sequence[int], answers: str) -> str:
    """Emit the walk along one answer a cell, with no label, so at any arity.

    The answers stand in every other cell left of the origin, the last nearest
    it, a one as ``62``; reads take the cells between.  A read is 31 or 32, and
    ``7V`` skips the ``1`` after it on a 31, once a unit of the input's weight; a
    32 moves onto blank cells, where every later test lets its move by.  A
    negative weight moves on a 0, by ``7W``.  The last step lands one cell right,
    on the answer.
    """
    marks = ("62" if bit == "1" else "" for bit in reversed(answers))
    out = "3" + "33".join(marks) + "3"
    for weight in weights:
        out += "B"
        if weight:
            out += _SIX_FIVE_HELD + ("7V1" if weight > 0 else "7W1") * abs(weight)
    return out + "13" + _six_five_const(48) + "A"


def _torus(a: int, b: int) -> str:
    """Return a cell of a 4 x 4 de Bruijn torus: each 2 x 2 window stands once."""
    a, b = a % 4, b % 4
    return "1" if (a + 3 * b * b + 6 * a * b + 5) % 8 < 4 else "0"


#: A decoder step.  ``(k, a, False)`` is ``7k`` and ``a``'s token, so every value
#: but k adds a (the page: "7n - skips the next instruction if the cell is equal
#: to n"); ``(None, a, False)`` the token alone, which every value adds ("6 - adds
#: 6 to the cell the PC is pointing to", and 5, -5 as ``2``, -6 as ``9``);
#: ``(k, d, True)`` is ``7k8q``, the tokens adding d and the q-th ``4``, so only
#: k adds d ("8n - jumps to the nth 4 in the code", "4 - jump pointer for 8").
type _Step = tuple[int | None, int, bool]
_TOKEN = {5: "5", 6: "6", -5: "2", -6: "9"}


@dataclass(frozen=True)
class _Codebook:
    """A value for each four answers of a cell, and the decoders that read them.

    The cell for rows ``4j`` to ``4j + 3`` holds ``values[answers]``; the last two
    inputs add 5 for the first and 6 for the second, so row 00, 01, 10 or 11 lands
    on the value plus 0, 6, 5 or 11.  ``decoders[V]`` brings every landing that
    answers 1 to V and no landing that answers 0 (the tests check all 64).
    """

    values: Mapping[str, int]
    decoders: Mapping[int, tuple[_Step, ...]]
    text: dict[str, str] = field(init=False)
    #: The marks that head the later blocks, the commonest the shortest: no stored
    #: value is one.  ``home`` ends the spaced walk home.
    marks: tuple[int, ...] = field(init=False)
    home: int = field(init=False)
    #: The adjacent walk's marks: 31 and 32 are reads.
    adjacent_marks: tuple[int, ...] = field(init=False)

    def __post_init__(self) -> None:
        stored = set(self.values.values())
        marks = sorted(
            (mark for mark in range(1, len(_LABELS)) if mark not in stored),
            key=lambda mark: len(_add(mark)),
        )
        home = marks.pop()
        adjacent = sorted(
            (mark for mark in (*marks, home) if mark not in (31, 32)),
            key=lambda mark: len(_add(mark)),
        )
        text = {answers: _add(value) for answers, value in self.values.items()}
        object.__setattr__(self, "text", text)
        object.__setattr__(self, "marks", tuple(marks))
        object.__setattr__(self, "home", home)
        object.__setattr__(self, "adjacent_marks", tuple(adjacent))


#: Four answers are a 2 x 2 window of the grid of values 5a + 6b, five a row of the
#: torus and six a column from (1, 1), where they are the window.  The decoders to
#: 30..33 here and below are spanning trees over the values that answer 1, by
#: Prim's rule from each root, an edge steps of 5 or 6 through values no 0 lands
#: on or a jump, whichever is shorter (``notes/size-round-26/six_five/tree2.py``).
_TORUS = _Codebook(
    {
        _torus(a, b) + _torus(a, b + 1) + _torus(a + 1, b) + _torus(a + 1, b + 1): (
            5 * (a - 1) + 6 * (b - 1)
        )
        for a in range(4)
        for b in range(4)
    },
    {
        30: (
            (12, 5, False), (12, 6, False), (15, 11, True), (26, -6, False),
            (32, 6, False), (32, 5, False), (None, -5, False), (None, -5, False),
            (34, 6, False), (34, 6, False), (34, 5, False), (34, -10, True),
            (24, 6, False), (None, 6, False),
        ),
        31: (
            (12, 5, False), (12, 6, False), (15, 11, True), (26, -6, False),
            (32, 6, False), (6, -6, False), (26, 5, False), (11, 10, True),
            (21, -5, False), (21, -6, False), (21, -6, False), (None, 5, False),
            (None, 5, False),
        ),
        32: (
            (12, 5, False), (12, 6, False), (15, 11, True), (26, -6, False),
            (32, 6, False), (6, -6, False), (26, 5, False), (11, 10, True),
            (21, -5, False), (21, -6, False), (27, 6, False), (None, 5, False),
        ),
        33: (
            (12, 5, False), (12, 6, False), (15, 11, True), (26, -6, False),
            (32, 6, False), (6, -6, False), (26, 5, False), (11, 10, True),
            (21, -5, False), (33, 6, False), (33, 6, False),
        ),
    },
)  # fmt: skip

#: A frozen constant, found offline by a bounded search: ``codesearch3.py 4 48 8
#: 12000`` in ``notes/size-round-26/six_five/``, 8 seeds x 12,000 annealing flips
#: of a set S of values in [-24, 40]; each four answers take the shortest value in
#: [-18, 18] whose four landings lie in S where they answer 1.  Objective: over 48
#: uniform tables of 64 cells from its own RNG (seed 1, not the benchmark's), the
#: mean of the fewest value tokens over the 16 free variants, plus the decoder's
#: chars to 32.  A rule would derive it (docs/roadmap.md, "Searches to replace with
#: rules"); the tests check every landing at each V.
_FREE_BOOK = _Codebook(
    {
        "0000": -7, "0001": -16, "0010": 7, "0011": -10, "0100": -12, "0101": -1,
        "0110": -11, "0111": 0, "1000": 12, "1001": -6, "1010": 11, "1011": 1,
        "1100": 10, "1101": -5, "1110": 6, "1111": 5,
    },
    {
        30: (
            (16, 6, False), (16, 5, False), (23, 6, False), (11, 1, True),
            (12, -6, False), (12, -5, False), (12, -5, False), (12, 6, False),
            (None, 6, False), (None, 6, False), (None, 6, False),
        ),
        31: (
            (16, 6, False), (16, 5, False), (16, -6, False), (17, 6, False),
            (22, 5, False), (22, 5, False), (22, 6, False), (22, -1, True),
            (None, 5, False), (None, 5, False),
        ),
        32: (
            (16, 6, False), (16, 5, False), (16, -6, False), (17, 6, False),
            (22, 5, False), (22, 5, False), (22, 6, False), (22, -1, True),
            (None, 5, False), (None, 6, False),
        ),
        33: (
            (16, 6, False), (16, 5, False), (16, -6, False), (17, 6, False),
            (22, 5, False), (22, 5, False), (22, 6, False), (22, -1, True),
            (None, 6, False), (None, 6, False),
        ),
    },
)  # fmt: skip

#: Race the free codebook ([ablations.free_codebook_20261228]) and the torus.
_FREE_CODEBOOK = True
_TORUS_CODEBOOK = True
#: Race the adjacent walk for the table with its last two inputs negated (x, y),
#: swapped and its answers complemented ([ablations.free_codebook_20261228]); the
#: table as it is last.
_FREE_VARIANTS = True
_VARIANTS = sorted(product((0, 1), repeat=4), key=lambda variant: not any(variant))


def _six_five_loops(inputs: int, book: _Codebook, labels: int) -> int:
    """Return how many of the walk's ``inputs`` seek a mark, at the fewest tokens.

    Seeking costs nine more than a step of no strides and a second label;
    ``2^h - 1`` blocks gain a mark.  ``labels`` are the walk's besides.
    """
    if not _MARK_LOOPS:
        return 0
    best = 1 << inputs, 0
    for h in range(1, min(inputs, _SIX_FIVE_MAX_LABEL - labels - inputs) + 1):
        marks = sum(
            1 + len(_add(book.marks[level])) << h - 1 - level for level in range(h)
        )
        best = min(best, (marks + 9 * h + (1 << inputs - h), h))
    return best[1]


#: Race the packed walk with its cells adjacent ([ablations.adjacent_cells_20261227]).
_ADJACENT = True
#: Let the first inputs seek a block's mark ([ablations.mark_loops]).
_MARK_LOOPS = True


def _decoder(steps: Sequence[_Step], label: int) -> tuple[str, int]:
    """Return the decoder's text and the labels used once it is written."""
    out = ""
    for key, step, only in steps:
        if key is None:
            out += _TOKEN[step]
        elif only:
            label += 1
            out += f"7{_LABELS[key]}8{_LABELS[label]}{_add(step)}4"
        else:
            out += f"7{_LABELS[key]}{_TOKEN[step]}"
    return out, label


def _six_five_packed(weights: Sequence[int], table: str) -> str:
    """Race the packed walks a codebook: adjacent by loops and variant, then spaced.

    ``""`` where none fits the labels.
    """
    books = [
        book
        for book, on in ((_FREE_BOOK, _FREE_CODEBOOK), (_TORUS, _TORUS_CODEBOOK))
        if on
    ]
    live = sum(1 for weight in weights if weight)
    counts = range(max(live - 1, 1)) if _MARK_LOOPS else (0,)
    variants = _VARIANTS if _FREE_VARIANTS else [(0, 0, 0, 0)]
    raced = []
    for book in books:
        if _ADJACENT:
            raced += [
                _six_five_adjacent(weights, table, loops, book, variant)
                for variant in variants
                for loops in counts
            ]
        raced.append(_six_five_spaced(weights, table, book))
    return min(filter(None, raced), key=len, default="")


def _variant(table: str, variant: tuple[int, ...]) -> str:
    """Return ``table`` with its last two inputs negated or swapped, answers flipped.

    ``variant`` is (x negated, y negated, answers complemented, x and y swapped).
    """
    nx, ny, complement, swap = variant

    def source(row: int) -> int:
        x, y = row >> 1 & 1, row & 1
        if swap:
            x, y = y, x
        return row & ~3 | (x ^ nx) << 1 | y ^ ny

    return "".join(
        "01"[(table[source(row)] == "1") != bool(complement)]
        for row in range(len(table))
    )


def _six_five_adjacent(
    weights: Sequence[int],
    table: str,
    loops: int,
    book: _Codebook = _TORUS,
    variant: tuple[int, ...] = (0, 0, 0, 0),
) -> str:
    """Emit the packed walk with its cells adjacent, ``loops`` inputs seeking marks.

    ``""`` past the labels, for under two inputs that matter, or over ``loops``.

    The cells are written right to left, one ``3`` a cell ("3 - moves the PC
    left"), so the walk starts at the table's left end and needs no home mark or
    home loop; the tape grows left.  A ``1`` strides two cells, so strides cost
    half and a seek steps two cells.  Reads take the cell left of the current
    block, which no later landing needs, and the last two inputs are read on the
    cell left of the landing cell, after a ``13`` where a read stepped left.  The
    last input's 1 sets that scratch back to 31 (32 where it is negated).  The
    decoder brings a 1 to V, one past the scratch (one short where complemented),
    and ``7V3`` stays on it or steps onto the scratch; a constant brings either to
    its answer, and ``A`` prints it ("A - output the cell as ASCII").
    """
    live = [i for i, weight in enumerate(weights) if weight]
    if len(live) < 2 or loops > len(live) - 2:
        return ""
    if [weights[i] for i in live[-2:]] != [2, 1]:
        return ""
    nx, ny, complement, swap = variant
    if any(variant):
        table = _variant(table, variant)
    stored = [[book.text[table[j : j + 4]]] for j in range(0, len(table), 4)]
    block = len(stored) >> loops
    for j in range(1, 1 << loops):
        level = (j & -j).bit_length() - 1
        stored[j * block].insert(0, _add(book.adjacent_marks[level]))
    cells = [text for cell in stored for text in cell]
    while cells and not cells[-1]:
        cells.pop()
    out = "3".join(reversed(cells)) + "3"
    label = reads = 0
    for at, weight in enumerate(weights):
        if at == live[-1] + 1:
            # Reads past the last that matters go left of the scratch, whose 31
            # the output starts from.
            out += "3"
        if at == live[-2] and reads:
            out += "13"
            reads = 0
        out += "B"
        if not weight:
            continue
        out += _SIX_FIVE_HELD
        cells_on = weight // 4
        if at in live[-2:]:
            first = at == live[-2]
            add = "5" if first != bool(swap) else "6"
            negated = nx if first else ny
            fix = "" if first else "62" if negated else "95"
            label += 1
            out += f"7{'V' if negated else 'W'}8{_LABELS[label]}13{add}3{fix}4"
        elif cells_on >= block and loops:
            level = (cells_on // block).bit_length() - 1
            seek, past = _LABELS[label + 1], _LABELS[label + 2]
            label += 2
            odd = "3" * ((cells_on + (1 << level)) % 2)
            mark = _LABELS[book.adjacent_marks[level]]
            out += f"7W8{past}{odd}417{mark}8{seek}4"
        elif cells_on == 1:
            out += "7W3"
            reads += 1
        else:
            chain = "7V1" * (cells_on // 2)
            jump = f"7W8{_LABELS[label + 1]}" + "1" * (cells_on // 2) + "4"
            if len(chain) <= len(jump):
                out += chain
            else:
                label += 1
                out += jump
    out += "1" if live[-1] + 1 < len(weights) else "13"
    if label > _SIX_FIVE_MAX_LABEL:
        return ""
    scratch = 32 if ny else 31
    one = scratch - 1 if complement else scratch + 1
    decoder, label = _decoder(book.decoders[one], label)
    if label > _SIX_FIVE_MAX_LABEL:
        return ""
    start = (49 if complement else 48) - scratch
    return out + decoder + f"7{_LABELS[one]}3" + _six_five_const(start) + "A"


def _six_five_spaced(
    weights: Sequence[int], table: str, book: _Codebook = _TORUS
) -> str:
    """Emit a positional walk storing four rows a cell.

    ``""`` past the labels, or for under two inputs that matter.

    The last two inputs read select within the cell: cell ``j`` holds rows ``4j``
    to ``4j + 3`` as one of sixteen short values, so the stored part and the
    strides shrink ([ablations.packed_fours]).  Inputs are read in the odd cells
    between.  Marks head the blocks in ruler order, so the first
    inputs move a block's width by running right to the next mark of their level
    ([ablations.mark_loops]); the others step.  Then the last two are read
    left of the landing cell and add to it, and the decoder brings the values
    that answer 1 to 32 and tests it.
    """
    live = [i for i, weight in enumerate(weights) if weight]
    inputs = len(live) - 2
    # The home loop's, the two last inputs', the test's and the tail's.
    labels = 6
    if inputs < 0 or inputs + labels > _SIX_FIVE_MAX_LABEL:
        return ""
    stored = ["1" + book.text[table[j : j + 4]] for j in range(0, len(table), 4)]
    loops = _six_five_loops(inputs, book, labels)
    block = len(stored) >> loops
    for j in range(1, 1 << loops):
        level = (j & -j).bit_length() - 1
        stored[j * block] = "1" + _add(book.marks[level]) + stored[j * block]
    label = 1
    home = _add(book.home)
    out = f"{home}{''.join(stored)}437{_LABELS[book.home]}813"
    for at, weight in enumerate(weights):
        if at == live[-2]:
            # To the cell before the landing cell.
            out += "1"
        out += "B"
        if not weight:
            continue
        out += _SIX_FIVE_HELD
        if weight >= 4 * block:
            mark = _LABELS[book.marks[(weight // 4 // block).bit_length() - 1]]
            seek, past = _LABELS[label + 1], _LABELS[label + 2]
            out += f"7W8{past}3417{mark}8{seek}34"
            label += 2
        elif weight // 4 in (1, 2):
            # A 32 moves onto blank cells, where the next test lets its move by.
            out += "7V1" * (weight // 4)
        else:
            label += 1
            step = "1" * (weight // 4) or f"13{7 - weight}3"
            out += f"7W8{_LABELS[label]}{step}4"
    decoder, label = _decoder(book.decoders[32], label)
    if label + 3 > _SIX_FIVE_MAX_LABEL:
        return ""
    # A 1 adds 1 on the cell right of the landing cell and joins a 0's 48.
    test, tail = _LABELS[label + 2], _LABELS[label + 3]
    return (
        out
        + f"13{decoder}7{_LABELS[32]}8{test}413628{tail}4134"
        + _six_five_const(48)
        + "A"
    )


def _six_five_const(value: int) -> str:
    """Instructions adding ``value``, 5 to 6, 10 to 12, 15 to 18 or at least 20.

    ``k = ceil(value / 6)`` tokens of ``6``/``5`` reach all of ``[5k, 6k]``.
    """
    k = -(-value // 6)
    return "6" * (value - 5 * k) + "5" * (6 * k - value)


def six_five_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return six_five(request.table)
