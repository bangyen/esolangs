"""BFStack Boolean program generator: a byte that counts down a ladder of entries.

The inputs' weights add up in a byte from zero.  The decoder tests before each
decrement and applies the differences between entries while unwinding, so the cell
below ends on the entry at that index (:func:`_chosen`).  Inputs before the last eight
branch instead, and their arms rejoin.

An entry is an answer, where the inputs' own place values or a few weighted sums index
the table, or a code for the four rows that the last two inputs pick from: its place in
a sequence holding every such pattern, so those inputs add their own place to it and
one shared lookup answers (:func:`_coded`).  A table that few states answer is one loop
that reads each input, the state in the cell on top (:func:`_walk`; n=12 two adjacent
ones: 180 chars).

Size:
    O(T) chars; parity and and are linear in n. n=10 parity: 161 chars,
    n=10 and: 163 chars, n=10 random 1847: 3,677 chars.
    Constants: n + 50 + b chars and commands, b the answer.

Decisions:
    A code dips below zero while its differences unwind, so cells must wrap
    or be signed.  Codes for 8 rows would move the cell
    64 steps an entry on average, 8 a row against the 2.8 a row of 4.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO, _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Reads one input as the 0 or 1 on top.
_READ = "," + "-" * _ASCII_ZERO
#: The values a cell holds, and the inputs whose place values index that many.
_BYTE = 256
_BLOCK_INPUTS = 8
#: A cyclic sequence holding each pattern of four rows once.
_PATTERNS = "0000100110101111"


def bfstack(truth_table: str) -> str:
    """Build a BFStack program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "," * n + _answer(bit) + "."
    lookup = input_weights(truth_table, n)
    built = [
        _summed(each.weights, each.table)
        for each in signed_lookups(lookup)
        if len(each.table) <= 1 << _BLOCK_INPUTS
    ]
    others = _coded(*lookup), _walk(truth_table, n)
    built += [program for program in others if program]
    return min([_summed(*lookup), *built], key=len)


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


def _coded(weights: Sequence[int], table: str) -> str | None:
    """Return the lookup of a code an entry, or None for under three inputs.

    The code is built in the cell over the answer, and the last two inputs the
    table reads add their own places to it.
    """
    if len(table) < 8:
        return None
    last = weights.index(2)
    codes = [
        (_PATTERNS * 2).index(table[row : row + 4]) for row in range(0, len(table), 4)
    ]
    chosen = _chosen([weight // 4 for weight in weights[:last]], codes)
    # The sequence is cyclic: the last code reaches three entries past it.
    answers = [*map(int, _PATTERNS + _PATTERNS[:3])]
    return f"{_answer('0')}>{chosen}{_index(weights[last:])}{_decoder(answers)}<."


def _walk(table: str, n: int) -> str | None:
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
    kept = essential_inputs(table, n)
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
