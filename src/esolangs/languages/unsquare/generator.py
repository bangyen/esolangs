"""Unsquare Boolean program generator: a stack lookup popped by input weight.

Entries are pushed reversed as ``O``/``I`` so row ``r`` sits at depth ``r``;
each input read pops its bit's weight, leaving the addressed entry on top.
Runs of equal cells use a counted loop when shorter.  The first ``d``
essential inputs branch instead of popping (``_depth``): each pushes only its
half, so those reads' ``2**k`` pops leave the program.  Interchangeable
inputs share a weight, so a symmetric table stores its answers by count.
Where the leading inputs leave only two tables, one lookup finds which and a
second reads that bit first (:func:`_split`).
A table a few states answer also races a loop that reads an input a pass and
looks up the next state (:func:`_walked`; two adjacent ones at n=12:
1,589 -> 160 chars).

Size:
    About 1.1 bytes per row, O(T), against 32.5 for a decision tree; n=10
    and: 128 chars, n=10 random 1847: 1,346 chars. Constants: 2n + 10/28 chars.
    Where shorter, a shared route (:mod:`.shared`) replaces the lookup:
    narrow_automaton(16, 4, 1) 2,410 against 67,694.  The state loop is
    shorter still on few states: 776 there.

Decisions:
    Run loops: no saving on seeded random tables at n=6/7 (runs fall short
    of the ~9-entry break-even); the saving lives on run-rich tables
    ([ablations.run_loops]).
    Branching reads: ``(m - 3) // 2`` levels ([ablations.branch_reads]).
"""

from collections.abc import Callable, Sequence
from itertools import groupby

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.unsquare.shared import shared_unsquare
from esolangs.runtime._program import Program


def _run(entry: str, count: int) -> str:
    """Push ``count`` copies of ``entry`` (``O``/``I``), by a loop when shorter.

    The accumulator is set to ``2 * (count // 2)`` by Horner's rule (``x``
    doubles, ``+`` adds two); each trip runs ``>``, pushes two, subtracts two
    and runs ``<``.
    """
    bits = bin(count // 2)[2:]
    setup = "OA+" + "".join("x" + "+" * (bit == "1") for bit in bits[1:])
    loop = setup + ">" + entry * 2 + "-<" + entry * (count % 2)
    return entry * count if count <= len(loop) else loop


def _runs(bits: str) -> str:
    """Return the run-counted pushes."""
    return "".join(
        _run("I" if entry == "1" else "O", len(list(run)))
        for entry, run in groupby(bits)
    )


def _pushes(bits: str) -> str:
    """Return the pushes that leave the accumulator alone."""
    return bits.translate(str.maketrans("01", "OI"))


#: Print the accumulator's bit.
_PRINT = "+" * (_ASCII_ZERO // 2) + "Po"


def _depth(m: int) -> int:
    """Branch levels for ``m`` essential inputs: ``(m - 3) // 2``, at least 0.

    Level ``d + 1`` swaps one read's ``2**(m-d-1)`` pops for ``2**d`` nodes of
    16 chars, paying while ``2**(m-d-1) + 10 > 16 * 2**d``; that holds up to
    ``(m - 3) // 2`` levels from m=5 (m=4 gains 2%).
    """
    return max(0, (m - 3) // 2)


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
    last = 0
    # A move no row makes repeats the one before, which costs no steps.
    moves = [
        2 * (last := last if to is None else to) + 2
        for to in (*found.moves[0], *found.moves[1])
    ]
    # A read 1 moves the state to the second row of moves.
    read = "iA>-<x>A" + "+" * states + "PIA<"
    step = _looked_up(moves, read) + "SA-PS"
    answers = [_ASCII_ZERO + bool(answer) for answer in found.answers]
    head = "OA+POA" + "+" * n + "PS"
    return head + ">" + step + "<" + _looked_up(answers) + "o"


def unsquare(truth_table: str) -> str:
    """Build an Unsquare program for a binary ``2**n``-entry table, MSB first.

    Index ``2**m - 1`` against ``2**m`` cells prevents underflow.  A constant
    half costs about log of its length (:func:`_run`).
    """
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        # 6 doubled three times is ASCII zero; odd 49 keeps the +2 spelling.
        literal = "OA+++xxx" if truth_table[0] == "0" else "IA" + "+" * 24
        return "iA" * n + literal + "Po"
    split = [_split(bit, rest) for _, bit, rest in split_tables(truth_table, n)]
    walked = _walked(truth_table, n)
    loops = [] if walked is None else [walked]
    return min([*_indexed(truth_table, _runs), *split, *loops], key=len)


def _split(bit: str, rest: str) -> str:
    """Leave ``bit``'s answer in the accumulator, where ``rest`` reads first.

    A branch tests it at once; a table goes on top of it by pushes alone, as
    a run's loop would lose it.
    """
    first = min(_indexed(bit, _runs), key=len).removesuffix(_PRINT)
    second = _indexed(rest, _pushes)
    return first + min((program.replace("iA", "", 1) for program in second), key=len)


def _indexed(truth_table: str, push: Callable[[str], str]) -> list[str]:
    """Return the lookups by row and by sum, their first entries by ``push``."""
    n = len(truth_table).bit_length() - 1
    weights, reduced = input_weights(truth_table, n)
    m = len(reduced).bit_length() - 1
    depth = _depth(m)
    ess = [i for i in range(n) if weights[i]]

    def node(rows: str, k: int, left: int) -> str:
        """Read inputs from ``k``; branch on the next ``left`` essential ones."""
        if left == 0:
            # Past a branch the accumulator is free.
            return (_runs if k else push)(rows[::-1])
        if not weights[k]:
            return "iA" + node(rows, k + 1, left)
        half = len(rows) // 2
        # ``IA`` marks the taken branch so ``x->`` skips the else part.
        return (
            "iA>-<x>"
            + node(rows[half:], k + 1, left - 1)
            + "IA<x->"
            + node(rows[:half], k + 1, left - 1)
            + "OA<"
        )

    first = (ess[depth - 1] + 1) if depth else 0
    lookup = node(reduced, 0, depth) + _popped(weights[first:])
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 2,995 -> 148 chars.
    counted = (
        push(answers[::-1]) + _popped(shared)
        for shared, _, answers in signed_sums(WeightedLookup(weights, reduced))
    )
    return [lookup, *counted]


def _popped(weights: Sequence[int]) -> str:
    """Return the reads popping each set input's weight, then the print.

    A negative weight pops on a 0, whose doubled bit less 2 is not zero.
    """
    reads = "".join(
        # The last pop is a table bit, so ``<`` exits without ``OA``.
        f"iA>-<x{'-' * (weight < 0)}>" + "A" * abs(weight) + "<" if weight else "iA"
        for weight in weights
    )
    return reads + "A" + _PRINT


def unsquare_request(request: GenerationRequest) -> Program:
    """Emit the shorter of the lookup and the shared route (:mod:`.shared`)."""
    lookup = unsquare(request.table)
    shared = shared_unsquare(request.table, len(lookup))
    return shared if shared is not None and len(shared) < len(lookup) else lookup
