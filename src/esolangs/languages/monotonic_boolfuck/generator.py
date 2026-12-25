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

A tree over the first inputs can instead write one word of rows, which one
shared reader indexes (:func:`_words`), up to four rows a blank cell: n=12
random 11,166 -> 8,553 chars.
A sum of the inputs, of either sign, that decides the table jumps over a flat
tape of the outputs (n=12 majority 8,096 -> 224 chars).  A negative weight
jumps on a 0, each such input ``_SHIFT`` entries further on both.
Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`): n=12 two adjacent ones 10,229 -> 413 chars.

Size:
    at most 9T/4 + O(sqrt T) chars in T = 2^n (words); n=4 parity: 124 chars,
    n=12 random 1847: 8,538 chars, n=16 parity: 276 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.monotonic_boolfuck.walk import walk
from esolangs.runtime._program import Program

#: Read onto ``p``, then set the next cell and consume the remaining bits there.
_READ = ",>1,,,,,,,<"
_LEAF = {"0": ";;;;<;;>;;", "1": "<;>;;;<;;>;;"}
#: From flat block j's offset 0 (0) with t[j] at offset 1: print t[j] + 0001100.
_FLAT_PRINT = ">;<;;;<1;;>;;"
#: Its mirror: from a word row's 0 with the row's bit on the left.
_WORD_PRINT = "<;>;;;>1;;<;;"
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
    if used := essential_inputs(truth_table, n):
        table = read_at(truth_table, used, n)
        built += [_words(table, used, n, low) for low in range(3) if low <= len(used)]
        if (summed := signed_sum(table, len(used))) is not None:
            weights = dict(zip(used, summed.weights, strict=True))
            jumps = [weights.get(i, 0) for i in range(n)]
            built.append(_flat_tape(jumps, summed.outputs))
        if (walked := walk(truth_table, n)) is not None:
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


def _go(start: int, end: int) -> str:
    """Move the pointer from cell ``start`` to cell ``end``."""
    return ">" * (end - start) + "<" * (start - end)


def _words(table: str, used: Sequence[int], total: int, low: int) -> str:
    """Let a tree over the first inputs write one word of rows, read once.

    ``table`` is over the ``used`` of ``total`` inputs.  A word runs left to
    right, its last row first, a block of ``2**low`` rows and a zero at a time;
    the pointer stops on the last zero, ``(0)``, and blank zeros precede the
    word.  Either arm of a node stops one cell right of its child, so h levels
    on every path is h past ``(0)`` and one reader, jumping left by powers of
    two, reaches the block in every word.  :func:`pick` reads the rest there.
    """
    n = len(used)
    # Balance the tree's nodes and blanks a word against the jumps.
    k = min(n, n // 2 + 2 + low // 2)
    high = n - k
    size = 1 << low
    gaps = ["," * (8 * (b - a - 1)) for a, b in pairwise([-1, *used, total])]

    def arm(depth: int, index: int) -> str:
        if depth == high:
            rows = table[index << k : (index + 1) << k][::-1]
            blocks = (rows[at : at + size] for at in range(0, len(rows), size))
            return ">" * (3 * low * (size + 1)) + "".join(
                ">" + block.replace("0", ">").replace("1", "1>") for block in blocks
            )
        zero, one = arm(depth + 1, 2 * index), arm(depth + 1, 2 * index + 1)
        ignored = f"<{gaps[depth]}>" if gaps[depth] else ""
        return f"{ignored}{_READ}[>>{one}]>[>{zero}>]"

    def passed(gap: str) -> str:
        """Drop ignored inputs at a zero, whose right cell is no longer read."""
        return f">1{gap}<" if gap else ""

    def zero(j: int) -> int:
        """Return the cell of the zero ``j`` blocks to the left."""
        return -j * (size + 1)

    def pick(depth: int, row: int, j: int) -> str:
        """Read an input on zero ``j``, then more or print, and stop on a zero.

        Zero ``j + 1`` is set, so a 1 runs the first loop and a 0 the second:
        the zeros after them are blank, and the first loop leaves two.
        """
        read = f"{passed(gaps[depth])},{_go(zero(j), zero(j + 1))}1,,,,,,,"
        arms = []
        for one in (1, 0):
            # The arm starts on a 1, whichever input ran it.
            start, to = zero(j + 1 - one), 2 * row + one
            if depth < n - 1:
                child = _go(start, zero(j + 2)) + pick(depth + 1, to, j + 2)
            else:
                turn, back = (
                    _go(zero(j + 2), zero(j + 1)),
                    _go(zero(j + 1), zero(j + 2)),
                )
                child = f"{gaps[-1]}{_go(start, -1 - to)};{_go(-1 - to, zero(j + 2))}"
                child += f";;;{turn};;{back};;"
            arms.append(f"[{child}]")
        step = _go(zero(j), zero(j + 1))
        return f"{read}{_go(zero(j + 1), zero(j))}{arms[0]}{step}{arms[1]}"

    reader = "<" * high
    for i in range(high, n - low):
        jump = "<" * ((size + 1) << (n - low - 1 - i))
        reader += f"{passed(gaps[i])}{_READ}[{jump}]"
    last = pick(n - low, 0, 0) if low else passed(gaps[-1]) + _WORD_PRINT
    # Only an input dropped at the root reads left of its entry cell.
    text = "1>" * bool(gaps[0] and high) + arm(0, 0) + reader + last
    while "><" in text:
        text = text.replace("><", "")
    return text


def monotonic_boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return monotonic_boolfuck(request.table)
