"""Subleq Boolean program generator: a stored table, a sum or a loop.

The base stores a digit a row and moves the load's address by each input's
weight (:mod:`bit_lookup`).  Three routes race it: 32 rows a literal
(:func:`_chunked`; n=12 random 8,554 -> 1,833 chars), a sum of the inputs at weights
of either sign (:mod:`summed_reads`; n=12, ``a < b`` on six bits each: 368
chars), and, where at most 127 states answer, one loop over the inputs
(:func:`_walked`; n=12 divisible by 3: 133 chars).  Ignored inputs are read and dropped.

Size:
    O(T) text, the shortest route; n=10 random 1847: 734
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
    if (packed := _chunked(weights, kept)) is not None:
        routes.append(packed)
    best = min(routes, key=len)
    summed = subleq_summed(truth_table, n, len(best))
    return best if summed is None else min(best, summed, key=len)


#: Low inputs a chunk packs: 32 rows a literal.
_PACKED = 5


def _chunked(weights: Sequence[int], table: str) -> str | None:
    """Return a lookup storing 32 rows a literal, or None below six inputs.

    The low inputs count the doublings that bring their row's bit to the top.
    ``R`` is the chunk less ``half - 1``, so positive where its top bit is 1;
    doubled, a 1 loses ``2 * half`` and either way ``half - 1`` comes back.
    """
    size = 1 << _PACKED
    if len(table) <= size:
        return None
    half = 1 << (size - 1)
    image = _Image()
    # The jump over the cells leaves 0 and 1 at zero.  The slot of weight -1 is
    # the last, and turns the 48 into the answer.
    image.emit(0, 0, "code", 48, 0, 1, 1, half, 2 * half, 1 - half)
    byte, one, count, value, twice, back = range(4, 10)
    slots = {}
    for i, weight in enumerate(weights):
        if weight:
            slots[i] = len(image.cells)
            image.emit(-(weight >> _PACKED or weight))
    image.mark("code")
    for i, weight in enumerate(weights):
        image.emit(-1, byte, 0)
        if weight:
            target = "load" if weight >= size else count
            image.emit(3, byte, len(image.cells) + 6, slots[i], target, 0)
    image.mark("load")
    image.emit("data", value, "loop")
    image.mark("loop")
    image.emit(one, count, "done")
    image.emit(value, 0, len(image.cells) + 3, 0, value, "low")
    image.emit(twice, value, "low")
    image.mark("low")
    image.emit(back, value, len(image.cells) + 3, 0, 0, "loop")
    image.mark("done")
    image.emit(1, value, "print", max(slots.values()), 3, 0)
    image.mark("print")
    image.emit(3, -1, 0, 0, 0, -1)
    image.mark("data")
    flipped = table.translate(str.maketrans("01", "10"))
    image.emit(*(int(flipped[at : at + size], 2) for at in range(0, len(table), size)))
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
