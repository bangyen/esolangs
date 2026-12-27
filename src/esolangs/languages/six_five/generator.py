"""6-5 Boolean program generator: the pointer walks a strip of the table.

Answers stand on every other cell, and each input, read between them where the
ones before it lead, moves the pointer on by its weight; an input the table
ignores is only read.  A constant table reads them all and prints.  Three programs
race the walk:

- One storing four rows a cell, whose first inputs run to a block's mark
  (:func:`_six_five_packed`).
- One loop over the inputs, for a table a few states answer (:mod:`.walk`; two
  adjacent ones at n=12: 85 chars, 2026-12-26).
- The same walk along the answers by a weighted sum of the inputs (``a < b`` at
  n=12: 817 chars, 2026-12-26).

Size:
    O(T) worst case, small where few states answer; n=10 parity: 79 chars,
    n=10 and: 70 chars, n=10 random 1847: 1,011 chars.
"""

import string
from collections.abc import Sequence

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


#: What adds each four answers to a blank cell, five a row of the torus and six a
#: column from (1, 1), where they are the window.  A 1 in the first of the last two
#: inputs adds 5 and one in the second 6, so the cell and 5 is a key exactly where
#: the answer is 1.
_PACKED_TEXT = {
    _torus(a, b) + _torus(a, b + 1) + _torus(a + 1, b) + _torus(a + 1, b + 1): _add(
        5 * (a - 1) + 6 * (b - 1)
    )
    for a in range(4)
    for b in range(4)
}
_PACKED_ONES = [
    _LABELS[key]
    for key in sorted(
        5 * a + 6 * b - 6 for a in range(5) for b in range(5) if _torus(a, b) == "1"
    )
]

#: The decoder: in each ``7k a`` the value k keeps and every other value adds a, so
#: the one-keys merge into ``_PACKED_CLASSES``, then tested, and no zero-key joins
#: them.  Found offline by a beam over such lists (45 chars against 81 for testing
#: the twelve keys; ``notes/size-round-5/six_five/design.py``); a test checks every
#: landing value.
_PACKED_MERGES = (
    (0, -6), (11, 5), (5, -6), (25, 5), (14, -5), (26, 6), (19, -6), (19, 5), (19, -6),
)  # fmt: skip
_PACKED_CLASSES = (1, 4, 19)
_TOKEN = {5: "5", 6: "6", -5: "2", -6: "9"}


#: The marks that head the later blocks, the commonest the shortest: no stored four
#: is one.  The last ends the walk home.
_SIX_FIVE_MARKS = sorted(
    (
        mark
        for mark in range(1, len(_LABELS))
        if _add(mark) not in _PACKED_TEXT.values()
    ),
    key=lambda mark: len(_add(mark)),
)
_SIX_FIVE_HOME = _SIX_FIVE_MARKS.pop()


#: Labels besides the walk's: the home loop's, the two last inputs' and the decoder's.
_PACKED_LABELS = 5 + len(_PACKED_CLASSES)


def _six_five_loops(inputs: int) -> int:
    """Return how many of the walk's ``inputs`` seek a mark, at the fewest tokens.

    Seeking costs nine more than a step of no strides and a second label;
    ``2^h - 1`` blocks gain a mark.
    """
    best = 1 << inputs, 0
    for h in range(1, min(inputs, _SIX_FIVE_MAX_LABEL - _PACKED_LABELS - inputs) + 1):
        marks = sum(
            1 + len(_add(_SIX_FIVE_MARKS[level])) << h - 1 - level for level in range(h)
        )
        best = min(best, (marks + 9 * h + (1 << inputs - h), h))
    return best[1]


def _six_five_packed(weights: Sequence[int], table: str) -> str:
    """Emit a positional walk storing four rows a cell.

    ``""`` past the labels, or for under two inputs that matter.

    The last two inputs read select within the cell: cell ``j`` holds rows ``4j``
    to ``4j + 3`` as one of sixteen short values, so the stored part and the
    strides shrink ([ablations.packed_fours]).  Inputs are read in the odd cells
    between.  Marks head the blocks in ruler order, so the first
    inputs move a block's width by running right to the next mark of their level
    ([ablations.mark_loops]); the others step.  Then the last two are read
    left of the landing cell and add to it, and the decoder merges the values
    that answer 1 and tests the few left.
    """
    live = [i for i, weight in enumerate(weights) if weight]
    inputs = len(live) - 2
    if inputs < 0 or inputs + _PACKED_LABELS > _SIX_FIVE_MAX_LABEL:
        return ""
    stored = ["1" + _PACKED_TEXT[table[j : j + 4]] for j in range(0, len(table), 4)]
    loops = _six_five_loops(inputs)
    block = len(stored) >> loops
    for j in range(1, 1 << loops):
        level = (j & -j).bit_length() - 1
        stored[j * block] = "1" + _add(_SIX_FIVE_MARKS[level]) + stored[j * block]
    label = 1
    home = _add(_SIX_FIVE_HOME)
    out = f"{home}{''.join(stored)}437{_LABELS[_SIX_FIVE_HOME]}813"
    for at, weight in enumerate(weights):
        if at == live[-2]:
            # From the last read's cell to the landing cell and the one before it.
            out += f"113{_six_five_const(5)}3"
        out += "B"
        if not weight:
            continue
        out += _SIX_FIVE_HELD
        if weight >= 4 * block:
            mark = _LABELS[_SIX_FIVE_MARKS[(weight // 4 // block).bit_length() - 1]]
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
    out += "13" + "".join(f"7{_LABELS[k]}{_TOKEN[a]}" for k, a in _PACKED_MERGES)
    one = _LABELS[label + len(_PACKED_CLASSES)]
    for skip, key in enumerate(_PACKED_CLASSES[:-1], label + 1):
        out += f"7{_LABELS[key]}8{_LABELS[skip]}8{one}4"
    out += (
        f"7{_LABELS[_PACKED_CLASSES[-1]]}8{_LABELS[label + len(_PACKED_CLASSES) + 1]}"
    )
    # A 1 adds 1 on the cell right of the landing cell and joins a 0's 48.
    tail = _LABELS[label + len(_PACKED_CLASSES) + 2]
    return out + f"413628{tail}4134" + _six_five_const(48) + "A"


def _six_five_const(value: int) -> str:
    """Instructions adding ``value``, 5 or at least 20, to the current cell.

    ``k = ceil(value / 6)`` tokens of ``6``/``5`` reach all of ``[5k, 6k]``.
    """
    k = -(-value // 6)
    return "6" * (value - 5 * k) + "5" * (6 * k - value)


def six_five_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return six_five(request.table)
