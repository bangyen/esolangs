"""Qrain Boolean programs from a strip of answers, a word of them or a loop.

``,`` reads an input as the queue ``b,0,0,0,1,1,0,0`` (the ASCII ``0``/``1``,
low bit first).  With the output queue empty ``+`` enqueues the negation of
the front bit, so it raises a flag on an empty cell and ``-`` clears it; an
answer bit is ``+`` for 1 and ``++-`` for 0.  ``.`` moves a queue to the output:
the answer bit, then the last byte's seven other bits, which are the same for
``0`` and ``1``.

The strip holds an answer a cell (:func:`_counted`): each read steps the
pointer on, and further by its place value on a 1.  Inputs the table cannot
tell apart share a weight, so the strip has an answer a sum
([ablations.class_weights]).

A prefix of the inputs can mark one word of answers for the rest to address
(:mod:`.lookup`), which takes a cell a digit of two rows and no more than 12n
cells to walk.

Raced after those (:func:`.lookup.quad_lookup`), a word whose cells each
start as ``100`` holds four rows a cell, the last two inputs', as a short
path of ``+`` and ``-`` from there (random n=14: 0.806).

A table a few states answer also races one loop over the inputs
(:mod:`.walk`; two adjacent ones at n=12: 7,234 -> 217 chars, 2026-12-26).

Constants drain later bytes into one scratch queue, print a literal low bit,
then complete the answer from the first byte's fixed seven-bit tail.

Size:
    O(T) characters: the word mostly from n=5 on random tables; n=4 parity: 95
    chars.
    A counted walk over m interchangeable essential inputs is 17m+21
    characters and 2 a zero output; an ignored input is at most 5.
    Constants: n+10-2b characters and commands, b the answer.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    readings,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.qrain.lookup import quad_lookup, word_lookup
from esolangs.languages.qrain.walk import walked
from esolangs.runtime._program import Program

#: Race words of four rows a cell after the shipped routes (ties keep those).
_QUADS = True


def _counted(lookup: SignedSum) -> str:
    """Walk left 3 cells an essential read and 3 more a unit of a 1's weight.

    Three tracks: each read takes a fresh queue on the first, so the walk
    of a 1 ends on an empty one; the table sits on the second, its last
    entry at cell 0 and one index fewer every 3 cells; the third holds the
    last read's flag and, two cells right of a read, the ignored bytes
    before it or, for the last read, after it: every input is read before
    the answer prints.

    After the last read at cell p, its flag at p - 1: a 1 clears the flag
    and prints the answer its weight's walk past p - 2; a 0 leaves the flag
    to drop the byte's low bit and print the answer at p - 2.  The byte's
    seven-bit tail follows.

    A negative weight walks on a 0: a flag, cleared by a 1, walks instead.
    """
    weights, _, table = lookup
    *before, last = (i for i, weight in enumerate(weights) if weight)
    if weights[last] < 0:
        weights, table = tuple(-weight for weight in weights), table[::-1]
    sets = ">>>".join("+" if bit == "1" else "++-" for bit in reversed(table))
    body = "".join(
        f",[-{'<' * 3 * weight}]<<<"
        if weight > 0
        else f",<+>[-<->]<[-{'<' * (-3 * weight)}]<<"
        if weight
        else ">>,<<"
        for weight in weights[:last]
    )
    body += "," + ">>,<<" * (len(weights) - 1 - last)
    walk = 3 * weights[last]
    final = f"<+>[-<-{'<' * (walk + 1)}.{'>' * (walk + 2)}]<[->-<<.>]>."
    return sets + ">" * (3 * len(before) + 2) + body.replace("<<>>", "") + final


def qrain(truth_table: str) -> str:
    """Return the shortest Qrain program for an MSB-first truth table."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        low = "+" if bit == "1" else "++-"
        return ",>" + "," * (n - 1) + ">" + low + ".<<-."
    programs, quads = [walked(truth_table)], []
    for kept in readings(truth_table, n):
        weights, table = projected = input_weights(truth_table, n, essential=kept)
        sums = [SignedSum(weights, 0, table), *signed_sums(projected)]
        programs += map(_counted, sums)
        if len(kept) > 1:
            programs.append(word_lookup(table, kept, n))
        if _QUADS:
            quads += _quads(table, kept, n)
    return min(filter(None, programs + quads), key=len)


def _quads(table: str, kept: list[int], n: int) -> list[str]:
    """Words of four rows a cell over the last k inputs, no more than 12n cells."""
    return [
        quad_lookup(table, kept, n, k)
        for k in range(2, len(kept) + 1)
        if 1 << (k - 2) <= 12 * n
    ]


def qrain_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return qrain(request.table)
