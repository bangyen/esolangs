"""Subleq Boolean program generator: a shared tree or a projected lookup.

Hoisted reads feed direct branches: on a 0 bit the byte is tested as read,
on a 1 bit it is negated first; the shorter tree ships. Equal residuals share
one entry; constant subtrees and ignored tests disappear. O(T/n) distinct
residuals have O(n)-digit addresses. A lookup stores a bit a row or a digit
a row pair; large tables use packed chunks. A sum of the inputs at weights
of either sign also races (:mod:`summed_reads`; n=12, ``a < b`` on six bits
each: 2,136 -> 368 chars), as does a count a class of interchangeable
inputs, tested class by class.
Where the table is two halves xored, one tree leaves a bit in a cell and a
second tests it last.  A table that at most 127 states answer also races one
loop over the inputs (:func:`_walked`; two adjacent ones at n=12: 406 ->
133 chars).
Unused byte-I/O branch operands are zero; literal-bearing constant cells stay.

Size:
    O(T) text, the shortest lookup or tree; n=10 random 1847: 1,356
    chars, n=10 parity: 124 chars (the state loop).  A summed read is 6 cells
    an essential input, 3 an ignored one and 3 a change of output by count.
    Constants use 7n+7 chars and n+1 commands; written bits are loaded-image
    bits + 4 + bl(3n+3) + bl(n).
"""

from collections.abc import Iterator
from functools import partial

from esolangs.generation.branch_decoder import hoisted_tree
from esolangs.generation.helpers import _validate_truth_table, in_input_order
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import Machine
from esolangs.generation.packed_decoder import _packed_nonconstant, _sbleq_constant
from esolangs.generation.projection import split_tables
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.summed_reads import subleq_classed, subleq_summed
from esolangs.generation.tape_walk import walks
from esolangs.runtime._program import Program


def subleq(truth_table: str) -> str:
    """Emit the shortest tree, lookup or summed read; constants read and print."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _sbleq_constant(n, bit, direct=True)
    lookup = _packed_nonconstant(truth_table, n, direct=True, race_bits=True)
    trees = (
        in_input_order(truth_table, partial(_subleq_shared, flip=flip))
        for flip in (False, True)
    )
    chained = _subleq_chained(truth_table, n)
    best = min(lookup, *trees, *chained, *_walks(truth_table, n), key=len)
    summed = subleq_summed(truth_table, n, len(best))
    counts = filter(None, (summed, subleq_classed(truth_table, n)))
    return min([best, *counts], key=len)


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


def _subleq_chained(table: str, n: int) -> Iterator[str]:
    """Yield two trees run in turn, the first one's answer in a cell."""
    for m, first, rest in split_tables(table, n):
        for flip in (False, True):
            yield hoisted_tree(
                first, tuple(range(m)), direct=True, flip=flip, rest=rest
            )


def _subleq_shared(table: str, perm: tuple[int, ...], *, flip: bool = False) -> str:
    """Fold constants and equal halves; emit each residual once."""
    return hoisted_tree(table, perm, direct=True, flip=flip)


def subleq_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return subleq(request.table)
