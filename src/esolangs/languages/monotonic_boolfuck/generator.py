"""Monotonic Boolean generator: a decision tree walked by pointer divergence.

No bit is ever cleared, so a branch cannot flip a flag.  The tree is laid out
along the tape instead: every node and leaf is entered on a zero cell whose
left neighbour is 1, and leaves the pointer on a zero cell to the right of
everything written.  A node reads its input bit ``x`` onto its entry cell
``p`` (the other seven bits of the byte are consumed at the 1 in ``p+1``,
which it sets), then runs ``[>>`` one ``>]>[>`` zero ``>]``.  On ``x=1`` the
first loop runs the one-subtree from ``p+2``, its ``]`` retests a zero cell
and exits, and the second ``[`` meets a zero cell and skips the zero-subtree.
On ``x=0`` the first loop is skipped and ``>`` lands on the 1 at ``p+1``, so
only the zero-subtree runs.  A leaf prints ``'0'``/``'1'`` (bits ``v 0 0 0 1
1 0 0``) reading the 1 on its left.  A constant span is a leaf and an input
whose halves are equal is consumed untested; both read the 1 on the entry
cell's left, ``<`` then eight ``,`` a byte then ``>``.
A constant table from two inputs loops over a 1 an input instead.

A tree over the first inputs can instead write one word of rows, which the last
inputs walk to the row's cell (:func:`_words`): n=12 random 1847 11,151 -> 7,377
chars; walked over blank cells, with no ruler set and none walked back, 7,051.
A sum of the inputs, of either sign, that decides the table jumps over a flat
tape of the outputs (n=12 majority 8,096 -> 224 chars, 2026-12-26).  A negative weight
jumps on a 0, each such input ``_SHIFT`` entries further on both.
Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`): n=12 two adjacent ones 10,229 -> 306 chars (2026-12-26).

Size:
    at most 2T + O(sqrt T) chars in T = 2^n (words); n=4 parity: 121 chars,
    n=12 random 1847: 7,051 chars, n=16 parity: 276 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.projection import read_at, readings, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.monotonic_boolfuck.walk import walk
from esolangs.runtime._program import Program

#: Read onto ``p``, then set the next cell and consume the remaining bits there.
_READ = ",>1,,,,,,,<"
_LEAF = {"0": ";;;;<;;>;;", "1": "<;>;;;<;;>;;"}
#: From flat block j's offset 0 (0) with t[j] at offset 1: print t[j] + 0001100.
_FLAT_PRINT = ">;<;;;<1;;>;;"
#: From a row's cell: the first 0 at it or left of it gives the other bits.
_WORD_PRINT = ";[<];;;>1;;<;;"
#: Blocks a negative weight's read moves at a 1.
_SHIFT = 3


def _consume(inputs: int) -> str:
    """Read ``inputs`` whole bytes on the set bit left of the entry cell."""
    return "<" + "," * (8 * inputs) + ">" if inputs else ""


def _test(zero: str, one: str) -> str:
    """Return the node reading an input, or reading past it to equal halves."""
    if zero == one:
        return _consume(1) + zero
    return f"{_READ}[>>{one}>]>[>{zero}>]"


def _tree(table: str, n: int) -> str:
    """Return the decision tree."""
    constant = constant_span_test(table)
    if n > 1 and constant(0, 1 << n):
        # The 1s absorb every byte, one an input, and the loop ends past them.
        ones = "1" + ">1" * (n - 1) + "<" * (n - 1)
        return ones + "[,,,,,,,,>]" + _LEAF[table[0]]

    def node(depth: int, start: int) -> str:
        size = 1 << (n - depth)
        if size == 1 or constant(start, start + size):
            return _consume(n - depth) + _LEAF[table[start]]
        return _test(node(depth + 1, start), node(depth + 1, start + size // 2))

    # Opposite adjacent moves touch no cell on the infinite zero tape.
    return ("1>" + node(0, 0)).replace("><", "")


def monotonic_boolfuck(truth_table: str) -> str:
    """Build a Monotonic Boolfuck program printing ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    built = [_tree(truth_table, n)]
    for used in filter(None, readings(truth_table, n)):
        table = read_at(truth_table, used, n)
        built.append(_words(table, used, n))
        if (summed := signed_sum(table, len(used))) is not None:
            weights = dict(zip(used, summed.weights, strict=True))
            jumps = [weights.get(i, 0) for i in range(n)]
            built.append(_flat_tape(jumps, summed.outputs))
        if (walked := walk(truth_table, used, n)) is not None:
            built.append(walked)
    return min(built, key=len)


def _flat_tape(weights: Sequence[int], indexed: str) -> str:
    """Lay out stride-2 blocks (0, bit) and jump each set input's weight in blocks.

    A negative weight jumps at a 0.  No bit clears, so the next block's zero is
    set first: a 1 steps over it onto zeros and a 0 meets it and jumps.  Either
    way the read goes three blocks further, which as many blank ones precede.
    """
    total = len(weights)
    indexed = "0" * (_SHIFT * sum(weight < 0 for weight in weights)) + indexed
    used = [i for i, weight in enumerate(weights) if weight]
    top = 2 * indexed.rfind("1") + 1
    setup = "".join(
        "1<" if cell % 2 == 1 and indexed[cell // 2] == "1" else "<"
        for cell in range(top, 0, -1)
    )
    parts = [setup]
    prev = -1
    for pos in used:
        if gap := pos - prev - 1:
            parts.append("<1" + "," * (8 * gap) + ">")
        if (weight := weights[pos]) > 0:
            parts.append(",<1,,,,,,,>[" + ">" * (2 * weight) + "]")
        else:
            jump = ">>" * (_SHIFT - 1 - weight)
            parts.append(f">>1<<,<1,,,,,,,>[>>]>>[{jump}]")
        prev = pos
    if trailing := total - used[-1] - 1:
        parts.append("<1" + "," * (8 * trailing) + ">")
    parts.append(_FLAT_PRINT)
    return "".join(parts)


def _words(table: str, used: Sequence[int], total: int) -> str:
    """Write a word of rows by a tree over the first inputs; the last move to the row.

    ``table`` is over the ``used`` of ``total`` inputs.  A tree over the first
    ``h = n - k`` writes its leaf's ``2**k`` rows in order on blank cells: every
    word starts ``2h`` cells right of the root and every arm ends ``2**k + h``
    cells past that.  An input 1 of the last ``k`` then moves right over blank
    cells as far as it weighs, so one fixed path left lands on the row's cell.
    """
    n = len(used)
    # Balance the tree's 20 or so characters a node against the rail's per input.
    k = min(n, n // 2 + 2)
    size, high = 1 << k, n - k
    ignored = ["," * (8 * (b - a - 1)) for a, b in pairwise([-1, *used, total])]
    # The cell left of each read is a 1, which swallows bits.
    gaps = [f"<{commas}>" if commas else "" for commas in ignored]

    def arm(depth: int, index: int) -> str:
        if depth == high:
            rows = table[index * size : (index + 1) * size]
            return rows.replace("0", ">").replace("1", "1>")
        zero, one = arm(depth + 1, 2 * index), arm(depth + 1, 2 * index + 1)
        return f"{gaps[depth]}{_READ}[>>{one}]>[>{zero}>]"

    # A read's padding bits set the cell left of the rail, which only moves
    # right; with no tree that cell would be the last row's.
    text = "1>" + arm(0, 0) + (">" if high == 0 else "")
    text += "".join(
        f"{gaps[high + i]},<,,,,,,,>[{'>' * (size >> i + 1)}]" for i in range(k)
    )
    if ignored[-1]:
        text += f"<{ignored[-1]}>"
    text += "<" * (size + high + (high == 0)) + _WORD_PRINT
    while "><" in text:
        text = text.replace("><", "")
    return text


def monotonic_boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return monotonic_boolfuck(request.table)
