"""6-5 Boolean program generator: the pointer walks a strip of the table.

Answers stand on every other cell, and each input, read between them where the
ones before it lead, moves the pointer on by its weight; an input the table
ignores is only read.  A constant table reads them all and prints.  Three programs
race the walk:

- One storing two rows a cell, whose first inputs run to a block's mark
  (:func:`_six_five_packed`).
- One loop over the inputs, for a table a few states answer (:mod:`.walk`; two
  adjacent ones at n=12: 85 chars).
- The same walk along the answers by a weighted sum of the inputs (``a < b`` at
  n=12: 817 chars).

Size:
    O(T) worst case, small where few states answer; n=10 parity: 79 chars,
    n=10 and: 70 chars, n=10 random 1847: 1,164 chars.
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
from esolangs.languages.six_five.walk import walked
from esolangs.runtime._program import Program

__all__ = ["six_five"]

# ``0..9A..Z`` names 0..35 per the spec; the interpreter's fallthrough
# past ``Z`` is undefined behaviour (``docs/limitations.md``), not a feature.
_LABELS = string.digits + string.ascii_uppercase
_SIX_FIVE_MAX_LABEL = len(_LABELS) - 1

#: The select read's -40, 48/49 to 8/9, in the fewest tokens: seven (``9`` is
#: -6, ``2`` is -5), not eight ``2``s.
_SIX_FIVE_NORMALIZE = "9999922"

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


#: What adds each pair of answers to a blank cell: 0, 6, -5 and -6.
_PACKED_TEXT = ("", "6", "2", "9")
#: The cell under the select bit, plus 6 and plus 10 more for a 1, where the
#: bit's answer of the pair is 1.
_PACKED_ONES = "01AM"


#: The cell that ends the walk home, and the marks that head the later blocks:
#: none is a stored pair, and the commonest is one token.
_SIX_FIVE_HOME = 10
_SIX_FIVE_MARKS = (5, 11, 12, 1, *range(15, 19), *range(20, 36))


#: Labels besides the walk's: the home loop's and the decoder's six.
_PACKED_LABELS = 7


def _six_five_loops(inputs: int) -> int:
    """Return how many of the walk's ``inputs`` seek a mark, at the fewest tokens.

    Seeking costs nine more than a step of no strides and a second label;
    ``2^h - 1`` blocks gain a mark.
    """
    best = 1 << inputs, 0
    for h in range(1, min(inputs, _SIX_FIVE_MAX_LABEL - _PACKED_LABELS - inputs) + 1):
        marks = sum(
            1 + len(_six_five_const(_SIX_FIVE_MARKS[level])) << h - 1 - level
            for level in range(h)
        )
        best = min(best, (marks + 9 * h + (1 << inputs - h), h))
    return best[1]


def _six_five_packed(weights: Sequence[int], table: str) -> str:
    """Emit a positional walk storing two rows a cell.

    ``""`` past the labels, or for a constant.

    The last input read selects within the cell: cell ``j`` holds rows ``2j`` and
    ``2j + 1`` as one of four one-token values, so the stored part and the
    strides both halve ([ablations.packed_pairs_20261217]).  Inputs are read in
    the odd cells between.  Marks head the blocks in ruler order, so the first
    inputs move a block's width by running right to the next mark of their level
    ([ablations.mark_loops]); the others step.  Then the select bit is read
    left of the landing cell, and the decoder jumps to the answer by the cell
    value plus ten for a 1.
    """
    if len(table) == 1:
        return ""
    select = max(i for i, weight in enumerate(weights) if weight)
    inputs = sum(map(bool, weights[:select]))
    if inputs + _PACKED_LABELS > _SIX_FIVE_MAX_LABEL:
        return ""
    stored = [
        "1" + _PACKED_TEXT[int(table[j : j + 2], 2)] for j in range(0, len(table), 2)
    ]
    loops = _six_five_loops(inputs)
    block = len(stored) >> loops
    for j in range(1, 1 << loops):
        level = (j & -j).bit_length() - 1
        stored[j * block] = (
            "1" + _six_five_const(_SIX_FIVE_MARKS[level]) + stored[j * block]
        )
    label = 1
    out = f"55{''.join(stored)}437{_LABELS[_SIX_FIVE_HOME]}813"
    for weight in (weight // 2 for weight in weights[:select]):
        out += "B"
        if not weight:
            continue
        out += _SIX_FIVE_HELD + "7W8"
        if weight >= block:
            mark = _LABELS[_SIX_FIVE_MARKS[(weight // block).bit_length() - 1]]
            out += _LABELS[label + 2] + f"3417{mark}8" + _LABELS[label + 1] + "34"
            label += 2
        else:
            label += 1
            out += _LABELS[label] + "1" * weight + "4"
    label += 1
    out += "11363B" + _SIX_FIVE_NORMALIZE + "798" + _LABELS[label] + "135534"
    # Inputs after the select bit are read into its spent cell.
    out += "B" * (len(weights) - 1 - select) + "13"
    one = _LABELS[label + len(_PACKED_ONES)]
    for skip, key in enumerate(_PACKED_ONES[:-1], label + 1):
        out += f"7{key}8{_LABELS[skip]}8{one}4"
    out += f"7{_PACKED_ONES[-1]}8{_LABELS[label + len(_PACKED_ONES) + 1]}"
    return out + "413" + _six_five_const(49) + "A0413" + _six_five_const(48) + "A"


def _six_five_const(value: int) -> str:
    """Instructions adding nonnegative ``value`` to the current cell, fewest first.

    ``k = ceil(value / 6)`` tokens of ``6``/``5`` reach all of ``[5k, 6k]``;
    below 20, ``6``s then ``62`` pairs.
    """
    k = -(-value // 6)
    if 5 * k <= value:
        return "6" * (value - 5 * k) + "5" * (6 * k - value)
    q, r = divmod(value, 6)
    # A remainder of five already satisfies 5*k <= value.
    return "6" * q + "62" * r


def six_five_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return six_five(request.table)
