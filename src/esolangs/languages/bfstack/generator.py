"""BFStack Boolean program generator: a byte that counts down a ladder of entries.

The inputs' weights add up in a byte from zero.  The decoder tests before each
decrement and applies the differences between entries while unwinding, so the cell
below ends on the entry at that index (:func:`_chosen`).  Inputs before the last eight
branch instead, and their arms rejoin.

An entry is an answer, where the inputs' own place values or a few weighted sums index
the table.  Or the program pushes a code for each four rows and each input pops its
weight in codes, the first inputs by whole groups, so the row's code is on top: its
place in a string holding every such pattern, to which the last two inputs add their
own (:func:`_popped`).  A table that few states answer is one loop that reads each
input, the state in the cell on top (:func:`_walk`; n=12 two adjacent ones: 180 chars,
2026-12-26).

Size:
    O(T) chars; parity and and are linear in n. n=10 parity: 161 chars,
    n=10 and: 163 chars, n=10 random 1847: 2,351 chars.
    Constants: n + 50 + b chars and commands, b the answer.

Decisions:
    A code is signed, so cells must wrap or be signed.  Four random rows cost 6.5
    chars: a push, 4.5 steps and a pop.  The string puts the patterns of few ones
    next to code 0.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output, de_bruijn
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    input_weights,
    read_at,
    readings,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Reads one input as the 0 or 1 on top.
_READ = "," + "-" * _ASCII_ZERO
#: The values a cell holds, and the inputs whose place values index that many.
_BYTE = 256
_BLOCK_INPUTS = 8
#: The de Bruijn cycle from its tenth digit, with a fifth 0 in its run of them.  Every
#: pattern of four rows starts at one of the places 0 to 16 but 8, where 0000 stands
#: again, and those of few ones are near it.
_PATTERNS = de_bruijn(4)[9:16] + "0" + de_bruijn(4)[:12]


def bfstack(truth_table: str) -> str:
    """Build a BFStack program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + _answer(bit) + "."
    built: list[str | None] = []
    for kept in readings(truth_table, n):
        lookup = input_weights(truth_table, n, essential=kept)
        built += [
            _summed(each.weights, each.table)
            for each in signed_lookups(lookup)
            if len(each.table) <= 1 << _BLOCK_INPUTS
        ]
        built += _summed(*lookup), _popped(*lookup), _walk(truth_table, kept, n)
    return min(filter(None, built), key=len)


def _answer(bit: str) -> str:
    """Push the digit ``bit``."""
    return ">" + "+" * (_ASCII_ZERO + int(bit))


def _index(weights: Sequence[int]) -> str:
    """Add each input's weight to the cell on top; a weight of 0 only reads."""
    return "".join(
        f"{_READ}[<{('-' if weight < 0 else '+') * abs(weight)}>]<" if weight else ",<"
        for weight in weights
    )


def _decoder(values: Sequence[int]) -> str:
    """Add ``values[index] - values[0]`` to the cell under the index on top.

    Index i enters i opens, and the next one is skipped on its zero.
    """
    unwinds = ""
    for low, high in pairwise(values):
        step = ("+" if high > low else "-") * abs(high - low)
        unwinds = (f"<{step}>]" if step else "]") + unwinds
    return "[-" * (len(values) - 1) + unwinds


def _chosen(weights: Sequence[int], values: Sequence[int]) -> str:
    """Add the entry of ``values`` at the inputs' summed ``weights`` to the top."""
    if not any(weights):
        return "+" * values[0] + ",<" * len(weights)
    if len(values) <= 1 << _BLOCK_INPUTS:
        # A negative weight is taken off an index that starts at their sum.
        taken = -sum(weight for weight in weights if weight < 0)
        index = "+" * taken + _index(weights)
        return f"{'+' * values[0]}>{index}{_decoder(values)}<"
    first, *rest = weights
    if not first:
        return ",<" + _chosen(rest, values)
    # The one arm clears the flag under the input.  Both arms pop down to the
    # cell and end one over it.
    one, zero = _chosen(rest, values[first:]), _chosen(rest, values[:first])
    return f">+{_READ}[<-<{one}>>]<[<{zero}>]<"


def _summed(weights: Sequence[int], table: str) -> str:
    """Return the lookup of one answer an entry."""
    return _answer("0") + _chosen(weights, [*map(int, table)]) + "."


def _group_inputs(codes: int) -> int:
    """How many inputs pick a group: one more costs 7 characters, a code in each 1."""
    return max(0, codes.bit_length() - 3) // 2


def _popped(weights: Sequence[int], table: str) -> str | None:
    """Return the pushes of a code for each four rows, or None for under three inputs.

    The first code is pushed last, and a 1 pops its weight in codes, so the row's
    code ends on top.  It is a place in ``_PATTERNS`` less 8, to which the last two
    inputs the table reads add their own; it is never 0.

    A 0 stands under each group of codes but the last, so the first inputs pop a group
    by running to it, ``[<]<``.  A 1 between the two is what the decoder finds
    under the group's last code.
    """
    if len(table) < 8:
        return None
    group = len(table) >> _group_inputs(len(table) // 4)
    pushes = ""
    for row in reversed(range(0, len(table), 4)):
        if (row + 4) % group == 0 and row + 4 < len(table):
            pushes += ">>+"
        block = table[row : row + 4]
        code = next(
            at - 8 for at in range(17) if at != 8 and _PATTERNS.startswith(block, at)
        )
        pushes += ">" + ("+" if code > 0 else "-") * abs(code)
    reads = ""
    for weight in weights:
        if weight < 4:
            reads += _index([weight])
        else:
            groups, rows = divmod(weight, group)
            reads += f"{_READ}[<{'[<]<' * groups}{'<' * (rows // 4)}>]<"
    # The place counts down on entering a level each.  Leaving, the first level's
    # ``<`` finds the cell under the place, a code or the 1 at the bottom: it turns
    # that into the answer and leaves two 0s on it, so the other levels skip.
    levels = "]".join(f"<[[-]{'+' * int(bit)}>]>" for bit in reversed(_PATTERNS))
    opens = "[-" * (len(_PATTERNS) - 1)
    return f">+{pushes}{reads}{'+' * 8}{opens}{levels}<<{'+' * _ASCII_ZERO}."


def _walk(table: str, kept: list[int], n: int) -> str | None:
    """Return the loop over the inputs of a machine that answers the table, if any.

    With ``S`` states the stack is, bottom first, the other answer less the first
    state's, three 0s, ``-S``, a 0 an input after the first, and ``S`` plus the
    start state.  A pass drops its flag and opens ``S`` levels on the cell under it.
    A state plus ``S`` reaches the core, which reads an input and adds the next state
    plus ``S`` to the cell below.  The ``-S`` leaves the last state bare: the levels
    close early and add its answer to the 0 below.  Left 0, that ends the loop over
    the one answer; else one more pass ends it over the other.

    The ignored inputs around the others are read and dropped.  One between them has
    a cell two states' ranges up, where either bit keeps the state.
    """
    first, last = kept[0], kept[-1]
    ignored = last - first >= len(kept)
    if (found := machine(read_at(table, kept, n))) is None:
        return None
    states = len(found.answers)
    if states * (4 if ignored else 2) > _BYTE:
        return None
    # A move no row makes may go anywhere.
    values = [to or 0 for half in found.moves for to in half]
    values += [*range(states)] * 2 * ignored
    cells = [2 * states * (at not in kept) for at in range(last, first, -1)]
    answers = [bool(answer) for answer in found.answers]
    closes = "]"
    for low, high in reversed([*pairwise(answers)]):
        closes += (f"<{'+' if high else '-'}>" if low != high else "") + "]"
    # The closes move the flag too, and must leave it set.
    flag = "+" if answers[0] == answers[-1] else ""
    return (
        ",<" * first
        + f">{'-' if answers[0] else '+'}>>>>{'-' * states}"
        + "".join(f">{'+' * cell}" for cell in cells)
        + f">{'+' * (states + found.start)}>+[<{'[-' * states}"
        + f"{_READ}[<{'+' * states}>]<{_decoder(values)}"
        + f"<{'+' * (states + values[0])}>{flag}>{closes}"
        + f"<]{',<' * (n - 1 - last)}<{'+' * (_ASCII_ZERO + answers[0])}."
    )


def bfstack_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return bfstack(request.table)
