"""oBrainfuck Boolean program generator: a tape-laid table indexed by the inputs.

The table, projected onto its m essential inputs, is written loop-free, row
``k``'s bit at cell ``k`` of ``t = 2^m``, and the head steps onto cell ``t``.
Each input byte is read there and reduced to 0 or 1; a one of essential input
``j`` moves the head right ``2^(m-1-j)`` cells inside ``[-...]``, and the
closer tests the untouched cell it landed on and exits.  The head ends at
``t + row``, steps back ``t`` and prints the bit.  An ignored input is read
and left for the next read to overwrite.  While a leading input has a
constant-zero side, only the rest is laid out and that side moves the head
into the zero block, when shorter.  Every loop is flat, so ordinal and
nested pairing agree.

Size:
    O(T): 3t + ones + 52m + (n - m) + 48 chars for t = 2^m rows of the
    projected table, ``ones`` its count of 1;
    n=4 parity: 312 chars, n=10 random 1847: 4,152 chars (Brainfuck's
    tree: 9,648).  Constant tables: n + 50 + b chars, b the answer.
    At n=16 a zero half takes 148,289 chars against 213,814 unfolded.

Decisions:
    The head moves by data, so the cell each read lands on must be zero for
    every row: reads use the zero block ``t..2t-1``, and the closing ``<``
    run of length t is the price.  Interleaving a scratch beside each bit
    instead costs 4t moves ([ablations.interleaved_scratch_20261117]).
    Marking the minority bit saves ``ones`` past t/2, but the complementing
    print needs a zero beside the bit, 3t more commands here.
"""

from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    constant_span_test,
)
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["obrainfuck"]


def obrainfuck(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after consuming all inputs."""
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    table = read_at(truth_table, essential, n)
    print_answer = "+" * _ASCII_ZERO + "."
    if not essential:
        # Reads land in cell 0; print from a clean neighbour.
        return "," * n + ">" + "+" * (table == "1") + print_answer
    # The zero cells t..2t-1 are the scratch; the head starts at cell t.
    layout = ">".join("+" * (bit == "1") for bit in table) + ">"
    # Essential input j of m moves the head 2^(m-1-j) rows on a one.
    stride = {i: 1 << (len(essential) - 1 - j) for j, i in enumerate(essential)}
    reads = "".join(
        "," + "-" * _ASCII_ZERO + "[-" + ">" * stride[i] + "]" if i in stride else ","
        for i in range(n)
    )
    return layout + reads + "<" * len(table) + print_answer


def _folded(truth_table: str) -> str | None:
    """Lay out only the rows past each leading input's zero side.

    While one half of the span is constant zero, its input's zero side moves
    the head ``t`` cells on into the scratch block, so the final step back
    lands on a zero cell instead of a stored row; a side-0 level tests a
    flag beside the read (one cell further each).  The rest is laid out and
    read as in :func:`obrainfuck`.  None when no half is constant zero.
    """
    n = _validate_truth_table(truth_table)
    constant = constant_span_test(truth_table)
    start, stop = 0, len(truth_table)
    sides: list[int] = []
    while not constant(start, stop):
        mid = (start + stop) // 2
        if constant(start, mid) and truth_table[start] == "0":
            sides.append(0)
            start = mid
        elif constant(mid, stop) and truth_table[mid] == "0":
            sides.append(1)
            stop = mid
        else:
            break
    if not sides:
        return None
    depth = len(sides)
    rest = truth_table[start:stop]
    essential = [depth + k for k in essential_inputs(rest, n - depth)]
    table = read_at(rest, [k - depth for k in essential], n - depth)
    t = len(table)
    layout = ">".join("+" * (bit == "1") for bit in table) + ">"
    reduce = "," + "-" * _ASCII_ZERO
    move = ">" * t
    # A side-1 level moves on its one; a side-0 level sets a flag the one
    # clears, then moves from the flag on a zero.
    reads = "".join(
        reduce + (f"[-{move}]" if side else f">+<[->-<]>[-{move}]") for side in sides
    )
    stride = {i: 1 << (len(essential) - 1 - j) for j, i in enumerate(essential)}
    reads += "".join(
        reduce + "[-" + ">" * stride[i] + "]" if i in stride else ","
        for i in range(depth, n)
    )
    back = t + sides.count(0)
    return layout + reads + "<" * back + "+" * _ASCII_ZERO + "."


def obrainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    shipped = obrainfuck(request.table)
    folded = _folded(request.table)
    return folded if folded is not None and len(folded) < len(shipped) else shipped
