"""Unsquare Boolean program generator: a stack lookup popped by input weight.

Cells of two rows (:func:`_pairs`) are pushed last first; each input read pops
its bit's weight, leaving the addressed cell on top.
The first ``d`` essential inputs branch instead of popping (``_depth``): each
pushes only its half, so those reads' ``2**k`` pops leave the program.
Interchangeable inputs share a weight, so a symmetric table stores its answers
by count.
A table a few states answer also races a loop that reads an input a pass and
looks up the next state (:func:`_walked`; two adjacent ones at n=12:
3,067 -> 160 chars, 2026-12-26).

Size:
    About 0.7 bytes per row, O(T), against 32.5 for a decision tree; n=10
    and: 128 chars, n=10 random 1847: 920 chars. Constants: 2n + 10/28 chars.

Decisions:
    Run loops ([ablations.run_loops]), two tables in turn and a diagram of
    shared subtables were retired: they saved 5.7%, 0.3% and nothing on the 12
    benchmark tables, against a bar of 10%.
    Branching reads: ``(m - 4) // 2`` levels (:func:`_depth`).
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


def _depth(m: int) -> int:
    """Branch levels for ``m`` essential inputs: ``(m - 4) // 2``, at least 0.

    Level ``d + 1`` swaps one read's ``2**(m-d-2)`` pops for ``2**d`` nodes of
    17 chars, paying while ``2**(m-d-2) + 11 > 17 * 2**d``: up to
    ``(m - 4) // 2`` levels, or 6 chars short of it at m=14.
    """
    return max(0, (m - 4) // 2)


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

    That input is doubled for :func:`_pairs`, under the reads that branch if any
    do.  The cell popped last is 0 or +-2 or 1; the loop makes it a bit.
    """
    ess = [i for i, weight in enumerate(weights) if weight]
    depth = _depth(len(ess))

    def node(cells: Sequence[str], k: int, left: int) -> str:
        """Read inputs from ``k``; branch on the next ``left`` essential ones."""
        if left == 0:
            return "A" * bool(depth) + _pairs(cells[::-1])
        if not weights[k]:
            return "iA" + node(cells, k + 1, left)
        half = len(cells) // 2
        # ``IA`` marks the taken branch so ``x->`` skips the else part.
        return (
            "iA>-<x>"
            + node(cells[half:], k + 1, left - 1)
            + "IA<x->"
            + node(cells[:half], k + 1, left - 1)
            + "OA<"
        )

    half = len(table) // 2
    cells = [a + b for a, b in zip(table[:half], table[half:], strict=True)]
    return (
        "iA" * ess[0]
        + "iA>-<x"
        + "P" * bool(depth)
        + node(cells, ess[0] + 1, depth)
        + _popped(weights[ess[depth] + 1 :], "OA")
        + "A>IA<"
        + _PRINT
    )


def _popped(weights: Sequence[int], leave: str = "") -> str:
    """Return the reads popping each set input's weight.

    A negative weight pops on a 0, whose doubled bit less 2 is not zero.
    """
    # A last pop of a table bit lets ``<`` exit; any other cell needs ``leave``.
    return "".join(
        f"iA>-<x{'-' * (weight < 0)}>" + "A" * abs(weight) + leave + "<"
        if weight
        else "iA"
        for weight in weights
    )


def unsquare_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return unsquare(request.table)
