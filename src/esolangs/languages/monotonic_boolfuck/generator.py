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

The first inputs can instead shift the pointer, from where a tree over the last
writes one word of rows; the row's cell is then the same for every shift
(:func:`_words`): n=12 random 1847 11,151 -> 7,377 chars.
A sum of the inputs, of either sign, that decides the table jumps over a flat
tape of the outputs (n=12 majority 8,096 -> 224 chars, 2026-12-26).  A negative weight
jumps on a 0, each such input ``_SHIFT`` entries further on both.
Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`): n=12 two adjacent ones 10,229 -> 306 chars (2026-12-26).

Size:
    at most 2T + O(sqrt T) chars in T = 2^n (words); n=4 parity: 124 chars,
    n=12 random 1847: 7,377 chars, n=16 parity: 276 chars.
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
    """Shift a word of rows by the first inputs, and read it where it is fixed.

    ``table`` is over the ``used`` of ``total`` inputs.  An input 1 of the first
    ``k`` moves right over as many cells as it weighs and sets them, so 1s lead
    back to the start.  From there a tree over the others writes the ``2**k`` rows
    they leave open, the last first, on blank cells.  Its arms stop as far right of
    their words, so one path goes back to those 1s, along them to the 0 before the
    start, and to the cell every shift leaves the row on.
    """
    n = len(used)
    # Balance the tree's 20 or so characters a node against five a shifted cell.
    k = min(n, (n + 3) // 2)
    size, high = 1 << k, n - k
    ignored = ["," * (8 * (b - a - 1)) for a, b in pairwise([-1, *used, total])]
    # The cell left of each read is a 1, which swallows bits.
    gaps = [f"<{commas}>" if commas else "" for commas in ignored]

    def arm(depth: int, low: int) -> str:
        if depth == high:
            rows = table[low :: 1 << high]
            return rows[::-1].replace("0", ">").replace("1", "1>")
        zero, one = arm(depth + 1, 2 * low), arm(depth + 1, 2 * low + 1)
        return f"{gaps[k + depth]}{_READ}[>>{one}]>[>{zero}>]"

    shift = "".join(
        f"{gaps[i]},<,,,,,,,>[>{'1>' * ((size >> i + 1) - 1)}]" for i in range(k)
    )
    back = "<" * (size + 3 * high + 1) + "[<]>" + ignored[-1]
    text = f"1>{shift}{arm(0, 0)}{back}{'>' * (size + 2 * high)}{_WORD_PRINT}"
    while "><" in text:
        text = text.replace("><", "")
    return text


def monotonic_boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return monotonic_boolfuck(request.table)
