"""Nandypants Boolean program generator: a stepped row of answers, or shared words.

Tape a holds the answers and each set input steps the pointer by its weight
(:func:`_summed`): the row's, or a sum's a few of which decide the table.  From
five inputs a banked layout keeps the input bits on tape b, and a row of ones
on tape a, scanned in from its end, dispatches to a shared suffix word by odd
label (:func:`esolangs.languages.nandypants._banks.bank_lookup`); from eight,
one marker cell stepped over empty ones races it
(:func:`esolangs.languages.nandypants._banks.marker_lookup`).  A table that few
states answer (:mod:`esolangs.generation.machine`) loops a block a state under
a counter of the inputs (:func:`_walk`); n=12 two adjacent ones: 121 chars
(2026-12-26).  A constant table may just read its inputs and print.

Size:
    About 5.5T characters as a row, Theta(T) in banks; n=4 parity: 80
    chars. n=10 random 1847: 1,033 chars, n=12 random: 3,244 chars.

Decisions:
    A space separates adjacent labels, since any digit run is one number.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.nandypants._banks import ONE, ZERO, bank_lookup, marker_lookup
from esolangs.runtime._program import Program


def nandypants(truth_table: str) -> str:
    """Build a Nandypants program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    lookup = WeightedLookup(*input_weights(truth_table, n, essential=used))
    # More steps than this would pass the ledger's sqrt T commands.
    sums = [
        each
        for each in signed_sums(lookup)
        if len(each.outputs) ** 2 <= 6 * len(truth_table)
    ]
    row = SignedSum(lookup.weights, 0, lookup.table)
    others = [_walk(truth_table, n), _banked(truth_table, n, used)]
    if (bit := constant_output(truth_table)) is not None:
        others.append("/" * 8 * n + "v" + (f"^{ONE}" if bit == "1" else ZERO[1:]))
    # Last, so a tie keeps the row-of-ones banks.
    others.append(_marker(truth_table, n, used))
    programs = [_summed(each) for each in (row, *sums)]
    return min([*programs, *(each for each in others if each)], key=len)


def _banked(table: str, n: int, used: list[int]) -> str | None:
    return bank_lookup(read_at(table, used, n), used, n) if len(used) >= 5 else None


def _marker(table: str, n: int, used: list[int]) -> str | None:
    """Race the marker banks over the inputs read and, where some are ignored, all.

    Counting an ignored input can reach a suffix-2 shape the others miss.
    """
    every = list(range(n))
    found = [
        marker_lookup(read_at(table, inputs, n), inputs, n)
        for inputs in ([used] if used == every else [used, every])
        if len(inputs) >= 5
    ]
    return min((each for each in found if each), key=len, default=None)


def _summed(counted: SignedSum) -> str:
    """Step tape a by each set input's weight, from the cell at sum 0.

    Tape a alternates a 1 with the answers, built leftward from cell 0, so the
    pointer starts under sum 0 and rests on a 1: ``/ L`` jumps over the step
    when the bit is 0.  The answer is the cell after the sum's; the 1 after that
    prints the byte's other bits, toggled against ``b`` set to 1.
    """
    build = "^" + "".join(
        "{^{^" if bit == "1" else "{{^" for bit in counted.outputs[::-1]
    )
    reads = "}}" * -counted.low
    for i, weight in enumerate(counted.weights):
        if weight:
            steps = ("}}" if weight > 0 else "{{") * abs(weight)
            reads += f"/{2 * i + 3}{steps}{2 * i + 3}///////"
        else:
            reads += "////////"
    return build + reads + r"}\}v^\\\^\\^\\"


def _walk(table: str, n: int) -> str | None:
    """Return the program looping a state machine's blocks, one a state, if any.

    Tape a holds n ones, a counter; b holds the bit read in cell 0, 1 in cell 1
    and the seven junk bits in cell 2.  A block steps the counter, prints its
    answer where it is out (odd label, taken on a = 0), else reads a byte and
    jumps: an odd label goes forward when b = 0, an even one back when b = 1,
    and ``v`` flips b.  A label pair ``2s+1``, ``2s+2`` heads state ``s``.
    """
    found = machine(table)
    if found is None:
        return None
    states = len(found.answers)
    done = [2 * states + 1, 2 * states + 3]
    end = 2 * states + 5
    # Junk at the head: a block reads the last byte's seven junk bits into
    # cell 0 first; the setup's odd 1 jumps past state 0's, as no byte is read.
    text = ">v<" + "}^" * n + "}1 "
    for state, moves in enumerate(zip(*found.moves, strict=True)):
        heads = f"{2 * state + 1} {2 * state + 2}///////" if state else "2///////1"
        text += f"{heads}{{>{done[bool(found.answers[state])]}</"
        flipped = False
        for bit, move in enumerate(moves):
            to = move or 0  # A move no row makes may go anywhere.
            if flipped != (bit ^ (to <= state)):
                text += "v"
                flipped = not flipped
            text += f"{2 * to + (1 if to > state else 2)} "
    # The counter leaves a = 0 and b on the 1; each printer's last byte too.
    return f"{text}{done[1]} ^{ONE}{end} {done[0]} {ZERO[1:]}{end}"


def nandypants_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return nandypants(request.table)
