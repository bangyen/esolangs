"""oBrainfuck Boolean program generator: a tape-laid table indexed by the inputs.

The table, projected onto its m essential inputs, is written loop-free, row
``k``'s bit at cell ``k`` of ``t = 2^m``, and the head steps onto cell ``t``.
Each input byte is read there and reduced to 0 or 1; a one of essential input
``j`` moves the head right ``2^(m-1-j)`` cells inside ``[-...]``, and the
closer tests the untouched cell it landed on and exits.  The head ends at
``t + row``, steps back ``t`` and prints the bit.  An ignored input is read
and left for the next read to overwrite.  While a leading input has a
constant-zero side, only the rest is laid out and that side moves the head
into the zero block, when shorter; a constant-zero quarter under the next
two inputs is skipped the same way, each moving on matching its side.
Every loop is flat, so ordinal and nested pairing agree.  From eight essential
inputs a chunk of rows is kept in cells instead and updated between two
counters (:mod:`esolangs.generation.two_counters`), in nests that close
together on an empty cell, where pairing does not matter.

Size:
    O(T): 3t + ones + 52m + (n - m) + 48 chars for t = 2^m rows of the
    projected table, ``ones`` its count of 1, or at most
    9t/4 + 52m + (n - m) + 99 with two rows a cell ([ablations.packed_pairs]);
    n=4 parity: 312 chars, n=10 random 1847: 2,033 chars.
    Constant tables: n + 50 + b chars, b the answer.
    Through n=5 a zero half or quarter folds away (:func:`_folded`).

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
from esolangs.generation.two_counters import CHUNK_BITS, two_counter_lookup
from esolangs.runtime._program import Program

__all__ = ["obrainfuck"]

_PAIRS = {"11": 0, "10": 1, "00": 2, "01": 3}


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


def _folded(truth_table: str, *, quarter: bool = False) -> str | None:
    """Lay out only the rows past each leading input's zero side.

    While one half of the span is constant zero, its input's zero side moves
    the head ``t`` cells on into the scratch block, so the final step back
    lands on a zero cell instead of a stored row; a side-0 level tests a
    flag beside the read (one cell further each).  The rest is laid out and
    read as in :func:`obrainfuck`.  ``quarter`` then folds a constant-zero
    quarter of the rest under its next two inputs: each moves on matching
    that quarter's side (``2Q`` and ``Q`` cells), so that quarter indexes past
    the three laid out, into the zeroed scratch.  None when nothing folds.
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
    depth = len(sides)
    rest = truth_table[start:stop]
    lead: list[tuple[int, int]] = []  # (side, cells) per leading quarter input
    if quarter:
        found = _zero_quarter(rest, n - depth)
        if found is None:
            return None
        table, below, matches = found
        essential = [depth + k for k in below]
        lead = [(side, len(table) // 3 << (1 - j)) for j, side in enumerate(matches)]
    elif not sides:
        return None
    else:
        essential = [depth + k for k in essential_inputs(rest, n - depth)]
        table = read_at(rest, [k - depth for k in essential], n - depth)
    t = len(table)
    layout = ">".join("+" * (bit == "1") for bit in table) + ">"
    reduce = "," + "-" * _ASCII_ZERO

    def step(side: int, cells: int) -> str:
        # A side-1 level moves on its one; a side-0 level sets a flag the
        # one clears, then moves from the flag on a zero.
        move = ">" * cells
        return reduce + (f"[-{move}]" if side else f">+<[->-<]>[-{move}]")

    reads = "".join(step(side, t) for side in sides)
    reads += "".join(step(side, cells) for side, cells in lead)
    sides += [side for side, _ in lead]
    depth += len(lead)
    stride = {i: 1 << (len(essential) - 1 - j) for j, i in enumerate(essential)}
    reads += "".join(
        reduce + "[-" + ">" * stride[i] + "]" if i in stride else ","
        for i in range(depth, n)
    )
    back = t + sides.count(0)
    return layout + reads + "<" * back + "+" * _ASCII_ZERO + "."


def _packed(truth_table: str, shift: int) -> str | None:
    """Store two rows a cell, so layout, strides and step back halve.

    A pair is the ``v`` in 0..3 for which its row at last input ``b`` is 0
    exactly when ``v + b`` is 2 or 3, laid out less ``shift``.  The other
    inputs pick the cell ``c``; the last is read beside it and added.  Cells
    ``c+1, c+2`` then hold ``v + b`` less 2 and 3, and a walk to the first
    zero stops 1, 2 or 3 right of ``c``, two short of a 0, 0 or 1
    ([ablations.packed_pairs]).  None below two essential inputs.
    """
    n = _validate_truth_table(truth_table)
    essential = essential_inputs(truth_table, n)
    if len(essential) < 2:
        return None
    table = read_at(truth_table, essential, n)
    codes = [_PAIRS[table[i : i + 2]] - shift for i in range(0, len(table), 2)]
    layout = "".join(("+" if v > 0 else "-") * abs(v) + ">" for v in codes)
    cells = len(codes)
    reduce = "," + "-" * _ASCII_ZERO
    *high, last = essential
    stride = {i: cells >> (j + 1) for j, i in enumerate(high)}
    reads = "".join(
        reduce + "[-" + ">" * stride[i] + "]" if i in stride else ","
        for i in range(high[-1] + 1)
    )
    # Clear from the side that needs no wrap: codes are -1..2 or -2..1.
    clear = ">" + ("+[-]" if shift == 1 else "-[+]")
    return "".join(
        (
            layout,
            reads,
            "<" * cells,
            "+" * shift,
            ">",
            "," * (last - high[-1] - 1),
            reduce,
            "[-<+>]",
            clear * 4,
            "+<<<---<--<",
            "[->+>+<<]",
            "," * (n - 1 - last),
            ">[>]>>",
            "+" * _ASCII_ZERO,
            ".",
        )
    )


def _zero_quarter(span: str, m: int) -> tuple[str, list[int], tuple[int, int]] | None:
    """Lay out ``span`` without a constant-zero quarter under its first two inputs.

    Returns the other quarters' rows, ordered by whether each input matches
    that quarter's side, the inputs indexed below them, and the sides.
    """
    size = len(span) // 4
    constant = constant_span_test(span)
    if m < 3 or constant(0, 2 * size) or constant(2 * size, 4 * size):
        return None
    for q in range(4):
        if span[q * size] == "0" and constant(q * size, (q + 1) * size):
            s, t = divmod(q, 2)
            order = sorted(range(4), key=lambda k: (k >> 1 == s, k & 1 == t))
            quarters = [span[k * size : (k + 1) * size] for k in order]
            # The fourth repeats the first, so it adds no essential input.
            below = [
                e
                for e in essential_inputs("".join([*quarters[:3], quarters[0]]), m)
                if e >= 2
            ]
            rows = read_at("".join([*quarters[:3], quarters[0]]), [0, 1, *below], m)
            return rows[: 3 * len(rows) // 4], below, (s, t)
    return None


def counter_widths(inputs: int) -> tuple[int, int, int]:
    """Split the inputs but the last for the two-counter lookup, with no forks."""
    cell = max((inputs - 2) // 2, inputs - 1 - CHUNK_BITS)
    return 0, inputs - 1 - cell, cell


def obrainfuck_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    folds = (_folded(request.table, quarter=q) for q in (False, True))
    packed = (_packed(request.table, shift) for shift in (1, 2))
    programs = [
        obrainfuck(request.table),
        *filter(None, folds),
        *filter(None, packed),
    ]
    n = _validate_truth_table(request.table)
    if len(essential_inputs(request.table, n)) >= 8:
        programs.append(two_counter_lookup(request.table, n, counter_widths))
    return min(programs, key=len)
