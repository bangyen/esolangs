"""Tubes Boolean program generator: the table in memory, indexed by pointer moves.

Row 0 writes the lookup table right to left into memory row 0, a ``◉`` per
1 entry and a ``═`` (memory pointer one cell right) between entries, so the
pointer ends on entry 0.  ``╖`` drops the pointer to memory row 1, and row 1
runs left through one gadget per input. ``◇`` reads the bit, and ``╤`` sends
a 1 left with a memory move, then ``w - 1`` ``═`` cells reach a fresh 0.
A 0 goes down around a plain detour. ``◉`` on both arms makes the cell 1,
which takes the merging ``┬`` left. A weight-0 input is a bare ``◇``.
``╚`` lifts the pointer onto the indexed entry, and ``◆`` prints it.

The weights are the essential inputs' binary place values, or inputs the table
cannot tell apart share a weight, whichever draws shorter, the table by a count a
class: the even inputs' count above the odd ones' at n=10 is 149 chars
against 1,805 (2026-12-26; [ablations.class_weights]).

Junctions: a table can instead be the block of code the function pointer turns
aside in, two entries a cell, by inputs that move the memory pointer over a
column of 1s (:mod:`.junctions`): about T + 20 sqrt(T) cells.

Walk: a table few states answer is walked, the state being the function
pointer's lane and the memory pointer counting the inputs, three rows a state
(:mod:`.walk`): n=12 two adjacent ones 132 cells (2026-12-26).

Transposed: an n=8 table can instead be a junction block heading right, the
plain inputs choosing its column and the climbed ones its row
(:mod:`.transposed`): 22 by 24 cells whatever the table, against 600 for random
n=8 by the junctions (2026-12-27; [ablations.transposed_20261227]).

All race on grid area, the lookup winning ties.

Size:
    At most 3max(2T, T + 3n + 4) cells.
    n=4 parity: 63 chars (lookup); n=8 random: 528 cells (transposed);
    n=10 random 1847: 1,721 chars, n=13 random 1847: 10,073 chars (both
    junctions).
"""

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.tubes.junctions import junctions
from esolangs.languages.tubes.transposed import transposed
from esolangs.languages.tubes.walk import walk
from esolangs.runtime._program import Program


def _writes(table: str) -> str:
    """Write ``table`` right to left, ending on entry 0."""
    return "═".join("◉" * (bit == "1") for bit in reversed(table))


def _walk(weights: tuple[int, ...]) -> tuple[str, str]:
    """Return the two rows that index by ``weights`` and lift, entry last.

    The beam enters at the right end heading left.  A 0 moves its input's
    weight; one ``◉`` more after a read, and a 1 does, as a negative weight
    wants.
    """
    mid, low = ["┘"], [" "]
    for weight in weights:
        if weight:
            if weight < 0:
                mid.append("◇")
                low.append(" ")
            mid += ["◇" if weight > 0 else "◉", "╤"]
            low += [" ", "┘"]
            mid += ["═" * (abs(weight) - 1), "◉", "┬"]
            low += ["─" * (abs(weight) - 1), "◉", "└"]
        else:
            mid.append("◇")
            low.append(" ")
    mid.append("┌┐◆▷")
    low.append("┘╚")
    right, left = "".join(mid)[::-1], "".join(low)[::-1]
    return right, left.rjust(len(right))


def _draw(lookup: SignedSum) -> str:
    """Draw ``lookup``; rows 1 and 2 are listed right to left."""
    top = "▶" + _writes(lookup.outputs) + "╖"
    right, left = _walk(lookup.weights)
    # Row 1 ends under the ``╖``; pad whichever side starts left of the other.
    shift = len(top) - len(right)
    pad = " " * max(0, shift)
    return "\n".join(
        (
            " " * max(0, -shift) + top,
            pad + right,
            (pad + left).rstrip(),
        )
    )


def tubes(truth_table: str) -> str:
    """Build a Tubes program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The cell right of the one the inputs land in is still 0.
        return "▶" + "◇" * n + "═" + "◉" * int(bit) + "◆▷"
    projected = input_weights(truth_table, n)
    candidates = [SignedSum(projected.weights, 0, projected.table)]
    candidates += signed_sums(projected)
    programs: list[str | None] = [min(map(_draw, candidates), key=len)]
    pairs = len(projected.table) // 2
    programs += [
        junctions(projected, 1 << high) for high in range(2, pairs.bit_length())
    ]
    if found := machine(truth_table):
        programs.append(walk(found, n))
    # Raced last at n=8 only, so a tie keeps the routes above.
    programs.append(transposed(truth_table))
    return min(filter(None, programs), key=grid_rank)


def tubes_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return tubes(request.table)
