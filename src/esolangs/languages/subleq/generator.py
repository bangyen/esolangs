"""Subleq Boolean program generator: a stored table, a sum or a loop.

The base stores a digit a row and moves the load's address by each input's
weight (:mod:`bit_lookup`).  Three routes race it: 32 rows a literal under one
loop that reads every input (:func:`_packed`; n=12 random 8,554 -> 1,570 chars),
a sum of the inputs at weights of either sign (:mod:`summed_reads`; n=12,
``a < b`` on six bits each: 368 chars), and, where at most 127 states answer,
one loop over the inputs (:func:`_walked`; n=12 divisible by 3: 133 chars).
Ignored inputs are read and dropped.

Size:
    O(T) text, the shortest route; n=10 random 1847: 544
    chars, n=10 parity: 124 chars (the state loop).  A summed read is 6 cells
    an essential input, 3 an ignored one and 3 a change of output by count.
    Constants use 7n+7 chars and n+1 commands; written bits are loaded-image
    bits + 4 + bl(3n+3) + bl(n).
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.bit_lookup import _Image, bit_lookup
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.packed_decoder import _sbleq_constant
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.summed_reads import subleq_summed
from esolangs.generation.tape_walk import walks
from esolangs.runtime._program import Program


def subleq(truth_table: str) -> str:
    """Emit the shortest lookup, sum or loop; constants read and print."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit, direct=True)
    weights, kept = input_weights(truth_table, n)
    routes = [bit_lookup(weights, kept, direct=True), *_walks(truth_table, n)]
    if len(kept) > 1 << _LOW:
        routes.append(_packed(weights, kept))
    best = min(routes, key=len)
    summed = subleq_summed(truth_table, n, len(best))
    return best if summed is None else min(best, summed, key=len)


#: Low inputs a literal packs: 32 rows.
_LOW = 5


def _packed(weights: Sequence[int], table: str) -> str:
    """Return a lookup storing 32 rows a literal, all inputs read by one loop.

    ``row`` starts at 49; doubled, less the byte, an input, it ends at
    ``2**n + 48`` less the row.  Each 32 taken off steps the load to the next
    literal, until 0 to 31 below zero is left: the doublings that bring the
    row's bit to the top.  ``value`` is ``half - 1`` less the literal, so it is
    negative where the top bit is 1; doubled, a 1 loses ``2 * half`` and either
    way ``half - 1`` comes back.

    An ignored input is read and dropped; one between two essential ones ends
    the loop, whose exit then goes to a block that drops it and starts the loop
    again for the next run.
    """
    m = len(table).bit_length() - 1
    # The reads before, between and after the runs of essential inputs, and the runs.
    gaps, runs = [0], [0]
    for weight in weights:
        if weight:
            runs[-1] += 1
        elif runs[-1]:
            gaps.append(1)
            runs.append(0)
        else:
            gaps[-1] += 1
    if runs[-1]:
        gaps.append(0)
    else:
        runs.pop()
    size = 1 << _LOW
    half = 1 << (size - 1)
    image = _Image()
    # The jump over the cells leaves 0 and 1 at zero: a spare and the byte.
    spare, byte = 0, 1
    image.emit(
        0, 0, "drop", 49, -1, half - 1, 48, 1 - runs[0], size, half + 1, 1 - half
    )
    row, less, value, answer, inputs, chunk, one, none = range(3, 11)

    def put(name: str, a: int | str, b: int | str, c: int | str = 0) -> None:
        """Take cell ``a`` from ``b``; a result not positive jumps to ``c``."""
        if name:
            image.mark(name)
        image.emit(a, b, c)

    image.mark("drop")
    image.emit(*(-1, byte, 0) * gaps[0])
    put("read", spare, spare, "double")
    put("double", row, spare, "twice")
    put("twice", spare, row)
    put("", -1, byte)
    put("", byte, row)
    put("", less, inputs, "read")
    if len(runs) > 1:
        # The exit's target steps on a block each time.
        image.emit(spare, spare)
        leave = len(image.cells)
        image.emit(leave + 1)
        for run in range(1, len(runs)):
            image.emit(*(-1, byte, 0) * gaps[run])
            here = len(image.cells)
            # The count left, 1, less the run is not positive: back to the loop.
            put("", here + 6, leave)
            put("", here + 7, inputs, "read")
            image.emit(-3 * gaps[run] - 8, runs[run])
    image.emit(*(-1, byte, 0) * gaps[-1])
    put("divide", chunk, row, "load")
    put("", less, "load")
    put("", spare, spare, "divide")
    put("load", "table", value, "decode")
    put("decode", less, row, "shift")
    put("", value, spare, "show")
    put("", less, answer)
    put("show", answer, -1)
    put("", spare, spare, -1)
    put("shift", value, spare, "zero")
    put("", one, spare, "add")
    put("zero", none, spare, "add")
    put("add", spare, value, "again")
    put("again", spare, spare, "decode")

    # Literal k serves the values up to 32k, from k = 2: rows in order, blanks around.
    last = (1 << m) + 48
    rows = "0" * size + table + "0" * size
    image.names["table"] = len(image.cells) - 1
    for end in range(2 * size, last + size, size):
        image.emit(int(rows[last - end + size : last - end + 2 * size], 2))
    return image.text()


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Return one loop moving a state machine through a table of addresses.

    A state is three cells: its two moves, each the next state's address
    less 48, and its answer.  ``P`` holds the state negated, so subtracting
    the byte read gives the move's address, which is written into the load's
    own operand.  Ignored inputs are read before and after the loop.
    """
    lead, tail = min(used), n - 1 - max(used)
    top = 3 * lead
    # Eight instructions of loop, one an ignored input, three to answer.
    one = top + 24 + 3 * tail + 9
    count, state, byte, zero, base = range(one + 1, one + 6)
    load, leave = top + 15, top + 24
    code: list[int] = []

    def put(a: int, b: int, c: int | None = None) -> None:
        code.extend((a, b, len(code) + 3 if c is None else c))

    for _ in range(lead):
        put(-1, byte, 0)
    put(-1, byte, 0)
    put(byte, state)
    put(load, load)
    put(state, load)
    put(state, state)
    put(0, state)
    put(one, count, leave)
    put(zero, zero, top)
    for _ in range(tail):
        put(-1, byte, 0)
    printed = leave + 3 * tail + 3
    put(state, printed)
    put(50, -1, 0)
    put(zero, zero, -1)
    code += [1, len(used), 48 - base - 3 * found.start, 0, 0]
    for *moves, answer in zip(*found.moves, found.answers, strict=True):
        code += [0 if to is None else base + 3 * to - 48 for to in moves]
        code.append(48 + bool(answer))
    return " ".join(map(str, code))


def _walks(table: str, n: int) -> Iterator[str]:
    """Yield :func:`_walked` where the ignored inputs are all outside it."""
    for found, used in walks(table, n):
        if len(used) == max(used) - min(used) + 1:
            yield _walked(found, used, n)


def subleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return subleq(request.table)
