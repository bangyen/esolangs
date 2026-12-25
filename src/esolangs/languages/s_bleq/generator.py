"""S*bleq Boolean program generator: a stored table, a sum, counts or a loop.

The base stores a digit a row and moves the load's address by each input's
weight (:mod:`bit_lookup`).  Four routes race it: 32 rows a literal
under one loop that reads every input (:func:`_packed`; n=12 random 8,579 ->
1,591 chars), a sum of the inputs at weights of either sign
(:mod:`summed_reads`; n=12, ``a < b`` on six bits each: 303 chars), a count a
class of interchangeable inputs, tested class by class (n=12 palindromes:
276 chars), and, where at most 127 states answer, one loop over the inputs
(:func:`_walked`; two adjacent ones at n=12: 214 chars).  Ignored inputs are
read and dropped.

Size:
    O(T) text; n=10 random 1847: 565 chars, n=10 parity: 174 chars,
    n=10 and: 113 chars (3 cells an input, 4 a change of output by count
    after the first). Constants use 7n+7 chars,
    n+1 commands and bl(3n+3)+bl(n) written bits.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.bit_lookup import _Image, bit_lookup
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.packed_decoder import _sbleq_constant
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.summed_reads import sbleq_classed, sbleq_summed
from esolangs.generation.tape_walk import walks
from esolangs.runtime._program import Program


def s_bleq(truth_table: str) -> str:
    """Emit the shortest lookup, sum, count or loop; constants read and print."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit)
    weights, kept = input_weights(truth_table, n)
    routes = [bit_lookup(weights, kept, direct=False), *_walks(truth_table, n)]
    if len(kept) > 1 << _LOW:
        routes.append(_packed(weights, kept))
    limit = min(map(len, routes))
    counted = sbleq_summed(truth_table, n, limit), sbleq_classed(truth_table, n)
    return min([*routes, *filter(None, counted)], key=len)


#: Low inputs a literal packs: 32 rows.
_LOW = 5


def _packed(weights: Sequence[int], table: str) -> str:
    """Return a lookup storing 32 rows a literal, all inputs read by one loop.

    ``row`` starts at 49; doubled, less the byte, an input, it ends at
    ``2**n + 48`` less the row.  Each 32 taken off steps the load to the next
    literal, until 0 to 31 below zero is left: the doublings that bring the
    row's bit to the top.  ``value`` is ``half - 1`` less the literal, so it is
    negative where the top bit is 1; doubled, a 1 loses ``2 * half`` and either
    way ``half - 1`` comes back.  A jump target is a cell, so the names used
    as targets are cells first.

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
    at: dict[str, int] = {}

    def cells(**values: int | str) -> None:
        for name, value in values.items():
            at[name] = len(image.cells)
            image.emit(value)

    def put(a: int, b: str | int, c: str = "less", *, name: str = "") -> None:
        """Take cell ``b`` from ``a``; a result not positive jumps to ``c``."""
        if name:
            image.mark(name)
        image.emit(a, at.get(b, b) if isinstance(b, str) else b, at[c])

    # The first instruction jumps by the fifth cell, over the others.
    image.emit(3, 3, 4)
    cells(spare=0, read="drop", row=49, less=-1, value=half - 1, answer=48)
    cells(load="load", decode="decode", double="double", shift="shift", zero="zero")
    cells(add="add", again="again", show="show", divide="divide")
    cells(
        start="read" if gaps[0] else 0,
        inputs=1 - runs[0],
        size=size,
        one=half + 1,
        none=1 - half,
    )
    if gaps[0]:
        cells(clear="clear")
    spare, row, value = at["spare"], at["row"], at["value"]

    image.mark("drop")
    image.emit(*(-2, 0, 0) * gaps[0])
    if gaps[0]:
        # The loop cannot start again at cell 0, which clears the spare.
        put(spare, "spare", "clear", name="read")
        image.mark("clear")
        put(spare, "row", "double")
    else:
        put(spare, "row", "double", name="read")
    put(row, "spare", name="double")
    put(row, -2)
    put(at["inputs"], "less", "start")
    if len(runs) > 1:
        # The exit's target is a cell in the block it goes to, which steps on a block.
        image.emit(spare, spare, len(image.cells) + 3)
        exit_ = len(image.cells)
        image.emit(exit_ + 1)
        for run in range(1, len(runs)):
            image.emit(*(-2, 0, 0) * gaps[run])
            here = len(image.cells)
            # The count left, 1, less the run is not positive: back to the loop.
            put(exit_, here + 6)
            put(at["inputs"], here + 7, "start")
            image.emit(-3 * gaps[run] - 8, runs[run])
    image.emit(*(-2, 0, 0) * gaps[-1])
    put(row, "size", "load", name="divide")
    image.uses.append((len(image.cells), "literal"))
    put(0, "less")
    put(spare, "spare", "divide")
    image.names["literal"] = len(image.cells) + 1
    put(value, "table", "decode", name="load")
    put(row, "less", "shift", name="decode")
    put(spare, "value", "show")
    put(at["answer"], "less")
    put(-3, "answer", name="show")
    put(spare, "spare", "less")
    put(spare, "value", "zero", name="shift")
    put(spare, "one", "add")
    put(spare, "none", "add", name="zero")
    put(value, "spare", "again", name="add")
    put(spare, "spare", "decode", name="again")

    # Literal k serves the values up to 32k, from k = 2: rows in order, blanks around.
    last = (1 << m) + 48
    rows = "0" * size + table + "0" * size
    image.names["table"] = len(image.cells) - 1
    for end in range(2 * size, last + size, size):
        image.emit(int(rows[last - end + size : last - end + 2 * size], 2))
    return image.text()


def _walked(found: Machine, used: set[int], n: int) -> str:
    """Return one loop moving a state machine through a table of addresses.

    A state is three cells: its two moves, each 48 less the next state's
    address, and its answer.  The state is held less 48, so adding the byte
    read gives the move's address, written into the load's own operand.  A
    jump target is a cell, so each is the address of the following
    instruction, or unused where the result is positive.
    """
    lead, tail = min(used), n - 1 - max(used)
    # Eleven instructions of loop, two an ignored input, five to answer.
    size = 3 * (11 + 2 * (lead + tail) + 5)
    one, count, state, spare, byte, zero, top, leave, halt = range(size, size + 9)
    code: list[int] = []
    targets: list[int] = []

    def put(a: int, b: int, c: int | None = None) -> None:
        """Add an instruction; ``c`` None falls through or jumps on."""
        if c is None:
            c = size + 9 + len(targets)
            targets.append(len(code) + 3)
        code.extend((a, b, c))

    def drop(times: int) -> None:
        for _ in range(times):
            put(byte, byte)
            put(byte, -2)

    drop(lead)
    start = len(code)
    load = start + 8 * 3 + 1
    put(byte, byte)
    put(byte, -2)
    put(state, byte, 0)
    put(load, load)
    put(spare, spare)
    put(spare, state)
    put(load, spare, 0)
    put(state, state)
    put(state, 0, 0)
    put(count, one, leave)
    put(zero, zero, top)
    after = len(code)
    drop(tail)
    printed = len(code) + 3 * 3 + 1
    put(spare, spare)
    put(spare, state)
    put(printed, spare, 0)
    put(-3, 50, 0)
    put(zero, zero, halt)
    # The table starts past 48, so a held state stays positive.
    base = max(49, size + 9 + len(targets))
    held = [1, len(used), base + 3 * found.start - 48, 0, 0, 0]
    data = [*held, start, after, -1, *targets]
    data += [0] * (base - size - len(data))
    for *moves, answer in zip(*found.moves, found.answers, strict=True):
        data += [0 if to is None else 48 - base - 3 * to for to in moves]
        data.append(48 + bool(answer))
    assert len(code) == size
    return " ".join(map(str, code + data))


def _walks(table: str, n: int) -> Iterator[str]:
    """Yield :func:`_walked` where the ignored inputs are all outside it."""
    for found, used in walks(table, n):
        if len(used) == max(used) - min(used) + 1:
            yield _walked(found, used, n)


def s_bleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return s_bleq(request.table)
