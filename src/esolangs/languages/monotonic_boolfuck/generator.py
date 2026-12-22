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
cell's left, ``<`` then eight ``,`` a byte then ``>``.  A node whose halves are
the two different leaves prints bit 0 itself (``x`` or its negation, by one
loop pair) and the shared ``0 0 0 1 1 0 0`` once.

From five essential inputs such a tree over the first of them instead writes
one word of rows, which one shared reader indexes ([ablations.word_tree]).

Size:
    Ceiling in T = 2^n: 5T + 13n + 10 - Z chars at n=2..4 (stride-2 tape
    blocks), then 3T + O(sqrt T) (words); n=4 parity: 132 chars,
    n=12 random 1847: 11,151 chars.
    Shared route: n=16 parity: 1,488 chars.
    Shared tape bands:
    mod3_narrow n=16 uses 3,212 chars.
    Constants from n=2: 3n+19+2b chars, 14n+9+2b commands, b the answer.
"""

from itertools import pairwise

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Read onto ``p``, then set the next cell and consume the remaining bits there.
_READ = ",>1,,,,,,,<"
#: Leaves ``'0'`` and ``'1'`` differ only in bit 0: print ``x`` or its negation
#: there, then the common ``0 0 0 1 1 0 0`` on the cells right of the 1 at ``p+1``.
_PAIR = {0: ";>>;;;<;;>;;", 1: "[>>;]>[;>>];;;<<;;>>;;"}
_LEAF = {0: ";;;;<;;>;;", 1: "<;>;;;<;;>;;"}


def _consume(inputs: int) -> str:
    """Read ``inputs`` whole bytes on the set bit left of the entry cell."""
    return "<" + "," * (8 * inputs) + ">" if inputs else ""


def monotonic_boolfuck(truth_table: str) -> str:
    """Build a Monotonic Boolfuck program printing ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    if (digit_value := constant_output(truth_table)) is not None:
        bit = int(digit_value)
        if n == 1:
            tail = ">" + _LEAF[0] if not bit else _LEAF[1][1:]
            return "1" + "," * 8 + tail
        # Ones absorb every byte; the loop advances to a fresh zero after n reads.
        return "1" + ">1" * (n - 1) + "<" * (n - 1) + "[,,,,,,,,>]" + _LEAF[bit]
    ids = subtree_ids(truth_table)

    def tree(depth: int, k: int, pending: int) -> str:
        """Code for subtable ``k`` at ``depth`` after ``pending`` untested inputs."""
        node = ids[depth][k]
        if node < 2:
            return _consume(pending + n - depth) + _LEAF[node]
        zero, one = 2 * k, 2 * k + 1
        if depth + 1 == n:  # two different leaves: print their shared byte once
            return _consume(pending) + _READ + _PAIR[ids[n][zero]]
        if ids[depth + 1][zero] == ids[depth + 1][one]:
            return tree(depth + 1, zero, pending + 1)
        return (
            f"{_consume(pending)}{_READ}[>>{tree(depth + 1, one, 0)}>]"
            f">[>{tree(depth + 1, zero, 0)}>]"
        )

    # Opposite adjacent moves touch no cell on the infinite zero tape.
    built = ("1>" + tree(0, 0, 0)).replace("><", "")
    counted = essential_inputs(truth_table, n)
    outputs = counted_outputs(read_at(truth_table, counted, n), len(counted))
    if outputs is not None:
        built = min(built, _counted(outputs, n, counted), key=len)
    # Stride-2 flat tape beats tree/shared on dense tables
    # ([ablations.flat_tape]); at n=5 random 219 chars to 664.
    built = min(
        built,
        _flat_tape(truth_table, n, essential_inputs(truth_table, n)),
        key=len,
    )
    if len(used := essential_inputs(truth_table, n)) >= 5:
        built = min(built, _words(truth_table, n, used), key=len)
    levels, answers = subtable_levels(truth_table)
    return _shared(levels, answers, len(built)) or built


#: From count k's offset 0: bit 0 is the output, then 0 0 0 1 1 0 0 from the
#: block's 0 at offset 1 and 1 at offset 2.
_PRINT_BLOCK = ";>;;;>;;<;;"
#: From flat block j's offset 0 (0) with t[j] at offset 1: print t[j] + 0001100.
_FLAT_PRINT = ">;<;;;<1;;>;;"
#: Its mirror: from a word row's 0 with the row's bit on the left.
_WORD_PRINT = "<;>;;;>1;;<;;"


def _flat_tape(truth_table: str, total: int, used: list[int]) -> str:
    """Lay out stride-2 blocks (0, bit) and index by power-of-two forward jumps."""
    indexed = read_at(truth_table, used, total)
    m = len(used)
    top = 2 * indexed.rfind("1") + 1
    setup = "".join(
        "1<" if cell % 2 == 1 and indexed[cell // 2] == "1" else "<"
        for cell in range(top, 0, -1)
    )
    parts = [setup]
    prev = -1
    for i, pos in enumerate(used):
        if gap := pos - prev - 1:
            parts.append("<1" + "," * (8 * gap) + ">")
        parts.append(",<1,,,,,,,>[" + ">" * (1 << (m - i)) + "]")
        prev = pos
    if trailing := total - used[-1] - 1:
        parts.append("<1" + "," * (8 * trailing) + ">")
    parts.append(_FLAT_PRINT)
    return "".join(parts)


def suffix_bits(inputs: int) -> int:
    """Balance 2^(n-k) tree nodes of 20 characters against 2^(k+1) of jumps."""
    return (inputs + 4) // 2


def _words(truth_table: str, total: int, used: list[int]) -> str:
    """Let a tree over the first inputs write one word of rows, read once.

    A word runs left to right, its last row first, as (bit, 0) pairs; the
    pointer stops on row 0's zero.  Either arm of a node stops one cell
    right of its child, so h levels on every path is h past row 0 and one
    reader, jumping left by powers of two, serves all words.
    """
    indexed = read_at(truth_table, used, total)
    gaps = [b - a - 1 for a, b in pairwise([-1, *used, total])]
    ids = subtree_ids(indexed)
    k = suffix_bits(len(used))
    high = len(used) - k

    def arm(depth: int, index: int, pending: int) -> str:
        if depth == high or ids[depth][index] < 2:
            drained = pending + sum(gaps[depth:high]) + high - depth
            start = index << (high - depth + k)
            rows = reversed(indexed[start : start + (1 << k)])
            word = "".join(">1>" if bit == "1" else ">>" for bit in rows)
            return _consume(drained) + word + ">" * (high - depth)
        pending += gaps[depth]
        zero, one = 2 * index, 2 * index + 1
        if ids[depth + 1][zero] == ids[depth + 1][one]:
            return arm(depth + 1, zero, pending + 1) + ">"
        return (
            f"{_consume(pending)}{_READ}[>>{arm(depth + 1, one, 0)}]"
            f">[>{arm(depth + 1, zero, 0)}>]"
        )

    reader = ["<" * high]
    for i, gap in enumerate(gaps[high:-1]):
        if gap:
            reader.append(">1" + "," * (8 * gap) + "<")
        reader.append(f"{_READ}[{'<' * (1 << (k - i))}]")
    if gaps[-1]:
        reader.append(">1" + "," * (8 * gaps[-1]) + "<")
    # Only inputs ignored before the root read left of its entry cell.
    built = "1>" * (gaps[0] > 0) + arm(0, 0, 0) + "".join(reader) + _WORD_PRINT
    return built.replace("><", "")


def _counted(outputs: str, inputs: int, used: list[int]) -> str:
    """Lay out one block per set count; each set input moves one block right.

    Block k holds output k at offset 0, a 0 and a 1 at offsets 1 and 2, and
    per input i a read cell (0) at 3 + 2i and a set consume cell beside it.
    Input i reads in the current block; on a 1, ``[`` walks a block right
    to the next block's unread cell, where ``]`` falls through.  After n
    inputs the pointer is in block[set count], which prints its byte.  Blocks
    hold the ``used`` inputs only: an ignored byte is read onto the set cell
    beside the pointer, which no bit can change.
    """
    n = len(outputs) - 1
    width = 3 + 2 * n
    ones = set()
    for k, bit in enumerate(outputs):
        base = k * width
        ones.update({base + 2, *(base + 4 + 2 * i for i in range(n))})
        if bit == "1":
            ones.add(base)
    # Set the cells right to left, ending on block 0's first read cell.
    code = [
        "1" * (cell in ones) + "<" * (cell > 0) for cell in range(max(ones), -1, -1)
    ]
    code.append(">>>")
    for i in range(inputs):
        if i not in used:
            # Before the first read the set cell is left (offset 2), after it
            # the read's consume cell is right.
            code.append("<,,,,,,,,>" if i < used[0] else ">,,,,,,,,<")
        else:
            code.append(">>" * (i > used[0]) + ",>,,,,,,,<[" + ">" * width + "]")
    code.append("<" * (3 + 2 * (n - 1)) + _PRINT_BLOCK)
    return "".join(code)


def monotonic_boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return monotonic_boolfuck(request.table)


def _shared(
    levels: list[list[tuple[int, int]]], answers: list[int], limit: int
) -> str | None:
    """Lay out one tape block per subtable, stopping at the incumbent size.

    Dispatch tests advance one cell per slot. Only the active block has a
    one at its corresponding slot. A taken guard lands in the next block's
    zero padding, where the remaining tests skip and advance to its base.
    """
    padding = 1 + max(map(len, levels))
    cursor = 0
    bands = []
    for width in [*map(len, levels), len(answers)]:
        stride = padding + width + 2
        bands.append(range(cursor + padding, cursor + width * stride, stride))
        cursor += width * stride

    start = bands[0][0]
    top = bands[-1][-1] + 2
    ones = {base + j for band in bands[:-1] for j, base in enumerate(band)}
    for base, bit in zip(bands[-1], answers, strict=True):
        if bit:
            ones.add(base)
        ones.add(base + 2)

    length = top - start + len(ones) + len(_PRINT_BLOCK)
    if length >= limit:
        return None
    guard_chars = len("[[]>[]]>")
    code = []
    for pairs, band, below in zip(levels, bands[:-1], bands[1:], strict=True):
        width = len(pairs)
        for j, (base, (zero, one)) in enumerate(zip(band, pairs, strict=True)):
            remaining = width - j
            # A one lands one cell earlier, so the zero guard sees padding.
            one_distance = below[one] - remaining - 1 - (base + width)
            zero_distance = below[zero] - remaining - (base + width + 1)
            length += (
                remaining + len(_READ) + one_distance + zero_distance + guard_chars
            )
            if length >= limit:
                return None
            code.append(
                "["
                + ">" * remaining
                + _READ
                + "["
                + ">" * one_distance
                + "]>"
                + "["
                + ">" * zero_distance
                + "]]>"
            )

    setup = "".join("1<" if cell in ones else "<" for cell in range(top, start, -1))
    return setup + "1" + "".join(code) + _PRINT_BLOCK
