"""Unsquare Boolean program generator: a stack lookup popped by input weight.

Cells of two rows (:func:`_pairs`) are pushed last first; each input read pops
its bit's weight, leaving the addressed cell on top.
A heavy read pops by a counter (:func:`_counted`), and a run of halving
weights at the front sums its bits into one counter first: random n=10 0.882
of the size, 12 tables (2026-12-27).  Each step of that sum is the same code,
so one loop may run it (:func:`_horner`): random n=8 0.794 (2026-12-27).
Reads that branched, each pushing only its half, went with it: they then cost
3, 21 and 73 chars at one, two and three levels, and kept a run to sqrt T
commands, now T.
Interchangeable inputs share a weight, so a symmetric table stores its answers
by count.
A table a few states answer also races a loop that reads an input a pass and
looks up the next state (:func:`_walked`; two adjacent ones at n=12:
3,067 -> 160 chars, 2026-12-26).

Size:
    About 0.65 bytes per row, O(T), against 32.5 for a decision tree; n=10
    and: 128 chars, n=10 random 1847: 719 chars. Constants: 2n + 10/28 chars.

Decisions:
    Run loops ([ablations.run_loops]), two tables in turn and a diagram of
    shared subtables were retired: they saved 5.7%, 0.3% and nothing on the 12
    benchmark tables, against a bar of 10%.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tape_walk import _filled
from esolangs.runtime._program import Program


def _pushes(bits: str) -> str:
    """Return the pushes of ``bits``, the last on top."""
    return bits.translate(str.maketrans("01", "OI"))


def _pairs(cells: Sequence[str]) -> str:
    """Return the pushes of ``cells``, each its answers for an input 0 and 1.

    The accumulator holds twice that input: it is not 0 on a 1 and, less 2,
    not 0 on a 0.  A cell that is not 0 is an answer of 1.
    """
    out, low = [], False
    for cell in cells:
        if cell in ("00", "11"):
            out.append("OI"[int(cell[0])])
        else:
            if low != (cell == "10"):
                out.append("+" if low else "-")
                low = not low
            out.append("P")
    return "".join(out)


#: Print the accumulator's bit.
_PRINT = "+" * (_ASCII_ZERO // 2) + "Po"


def _looked_up(values: Sequence[int], between: str = "") -> str:
    """Replace the state ``2j + 2`` on top by ``values[j]``, ``between`` run first.

    The values go under the state, each swapped down, over a 0 that ends the
    drain; so each is even or a character code, never 0 or 1.
    """
    out, acc = ["OS"], None
    for value in reversed(values):
        if acc is None or (value - acc) % 2:
            out.append(("IA" if value % 2 else "OA") + "+" * (value // 2))
        else:
            step = value - acc
            out.append(("+" if step > 0 else "-") * (abs(step) // 2))
        out.append("PS")
        acc = value
    # Drop j values from under the state, then it, then those below the top.
    return "".join(out) + between + "A-P>SAA-P<ASA>SA<"


def _walked(truth_table: str, n: int) -> str | None:
    """One pass an input over ``[count, state]``; None if too many states."""
    if (found := machine(truth_table)) is None:
        return None
    states = len(found.answers)
    # A move no row makes repeats the one before, which costs no steps.
    moves = [2 * to + 2 for to in _filled([*found.moves[0], *found.moves[1]])]
    # A read 1 moves the state to the second row of moves.
    read = "iA>-<x>A" + "+" * states + "PIA<"
    step = _looked_up(moves, read) + "SA-PS"
    answers = [_ASCII_ZERO + bool(answer) for answer in found.answers]
    head = "OA+POA" + "+" * n + "PS"
    return head + ">" + step + "<" + _looked_up(answers) + "o"


def unsquare(truth_table: str) -> str:
    """Build an Unsquare program for a binary ``2**n``-entry table, MSB first.

    Index ``2**m - 1`` against ``2**m`` cells prevents underflow.
    """
    n = _validate_truth_table(truth_table)
    if (answer := constant_output(truth_table)) is not None:
        # 6 doubled three times is ASCII zero; odd 49 keeps the +2 spelling.
        literal = "OA+++xxx" if answer == "0" else "IA" + "+" * 24
        return "iA" * n + literal + "Po"
    programs = _indexed(truth_table, n)
    if (walked := _walked(truth_table, n)) is not None:
        programs.append(walked)
    return min(programs, key=len)


def _indexed(truth_table: str, n: int) -> list[str]:
    """Return the lookups by row, by pair of rows and by sum."""
    lookup = WeightedLookup(*input_weights(truth_table, n))
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 2,995 -> 148 chars (2026-12-26).
    programs = [
        _pushes(answers[::-1]) + _popped(weights) + "A" + _PRINT
        for weights, answers in (
            lookup,
            *((shared.weights, shared.outputs) for shared in signed_sums(lookup)),
        )
    ]
    if (paired := _paired(*lookup)) is not None:
        programs.append(paired)
    return programs


def _paired(weights: Sequence[int], table: str) -> str | None:
    """Look up a cell of two rows, told apart by the first essential input.

    That input is doubled for :func:`_pairs`.  The cell popped last is 0 or
    +-2 or 1; the loop makes it a bit.
    """
    first = next(i for i, weight in enumerate(weights) if weight)
    half = len(table) // 2
    cells = [a + b for a, b in zip(table[:half], table[half:], strict=True)]
    return (
        "iA" * first
        + "iA>-<x"
        + _pairs(cells[::-1])
        + _popped(weights[first + 1 :], "OA")
        + "A>IA<"
        + _PRINT
    )


def _counted(build: str, step: str = "-") -> str:
    """Pop the cells ``build`` counts, from an accumulator of +-2, then the count.

    ``build`` leaves twice the count, signed; the count goes on top, and each
    pass swaps a cell up, drops it and ``step``s the count to 0, ending the loop.
    """
    return build + "P>SAA" + step + "P<A"


def _read(weight: int, leave: str) -> str:
    """Return a read popping ``weight`` cells if set, counted where shorter.

    A negative weight pops on a 0, whose doubled bit less 2 is not zero.
    """
    if not weight:
        return "iA"
    sign = "-" if weight < 0 else "+"
    # A last pop of a table bit lets ``<`` exit; any other cell needs ``leave``.
    pops = "A" * abs(weight) + leave
    # From +-2 to +-2|w| by binary digits: x doubles, the sign adds a 1.
    build = "".join("x" + sign * int(bit) for bit in f"{abs(weight):b}"[1:])
    if (loop := _counted(build, "+" if weight < 0 else "-")) and len(loop) < len(pops):
        pops = loop
    return f"iA>-<x{'-' * (weight < 0)}>{pops}<"


def _halving(weights: Sequence[int]) -> int:
    """Return how many leading weights are powers of two, each half the last."""
    run = 0
    for weight in weights:
        if (
            weight <= 0
            or weight & (weight - 1)
            or (run > 0 and 2 * weight != weights[run - 1])
        ):
            break
        run += 1
    return run


#: Race a halving run summed by one loop beside the one written out.
_LOOPED = True

#: One Horner pass over ``[..., S]`` with the pass count k in the accumulator:
#: S becomes 2S + 2y for the read y, and k drops by 2.
_HORNER = "PSAxPiA>-<x>A+POA<SA-"


def _even(value: int) -> str:
    """Spell the even ``value`` >= 2 into the accumulator: ``OA``, then + or x."""
    half = value // 2
    binary = "OA+" + "".join("x" + "+" * int(bit) for bit in f"{half:b}"[1:])
    return min("OA" + "+" * half, binary, key=len)


def _horner(size: int, last: int) -> str:
    """Sum ``size`` halving reads into twice the count, the last of weight ``last``.

    A 0 seeds the sum, then one loop runs :data:`_HORNER` ``size`` times on a
    count of ``2 * size``; doubling by the last weight counts the cells.
    """
    return "O" + _even(2 * size) + ">" + _HORNER + "<A" + "x" * (last.bit_length() - 1)


def _popped(weights: Sequence[int], leave: str = "") -> str:
    """Return the reads popping each set input's weight, the shortest way.

    A run of halving weights from the first set read may count at once: the
    first read leaves twice its bit, each next doubles the sum and adds twice
    its bit, and doubling by the last weight counts the cells.  Each such step
    is the same code, so one loop may run it instead (:func:`_horner`).
    """
    reads = [_read(weight, leave) for weight in weights]
    best = "".join(reads)
    start = next((i for i, weight in enumerate(weights) if weight), len(weights))
    run = weights[start:]
    halving = _halving(run)
    builds = [
        (
            size,
            "iA>-<x" + "xPiA>-<x>A+POA<A" * (size - 1) + "x" * (last.bit_length() - 1),
        )
        for size, last in enumerate(run[:halving], 1)
    ]
    if _LOOPED:
        builds += [
            (size, _horner(size, run[size - 1])) for size in range(2, halving + 1)
        ]
    for size, build in builds:
        if loop := _counted(build):
            tail = "".join(reads[start + size :])
            if _LOOPED and size == halving:
                # Past an ignored read, the next run is summed on its own.
                tail = _popped(weights[start + size :], leave)
            program = "".join(reads[:start]) + loop + tail
            if len(program) < len(best):
                best = program
    return best


def unsquare_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return unsquare(request.table)
