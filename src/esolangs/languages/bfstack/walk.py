"""BFStack's walk of a state machine: one loop that reads every input.

With ``S`` states the stack is, bottom first, the other answer less the first
state's, three 0s, ``-S``, a 0 an input after the first, and ``S`` plus the
start state.  A pass drops its flag and opens ``S`` levels on the cell under it.  A
state plus ``S`` reaches the core, which reads an input and adds the next state
plus ``S`` to the cell below.  The ``-S`` leaves the last state bare: the levels
close early and add its answer to the 0 below.  Left 0, that ends the loop over
the one answer; else one more pass ends it over the other.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from itertools import pairwise

from esolangs.generation.helpers import _ASCII_ZERO
from esolangs.generation.machine import Machine

#: The values a cell holds.
_BYTE = 256


def _orders(found: Machine) -> Iterator[list[int]]:
    """Yield the states as found, by their move on 0, and so with an answer first."""
    states = range(len(found.answers))
    yield list(states)
    zeros, ones = (
        [len(states) if to is None else to for to in half] for half in found.moves
    )
    by_zero = sorted(states, key=lambda state: (zeros[state], ones[state]))
    yield by_zero
    for first in (False, True):
        yield sorted(by_zero, key=lambda state: bool(found.answers[state]) != first)


def _filled[T](values: Sequence[T | None]) -> list[T]:
    """Return ``values``, a free one taking the one before it, or the first set."""
    last = next(value for value in values if value is not None)
    return [last := last if value is None else value for value in values]


def _walk(
    found: Machine,
    order: Sequence[int],
    n: int,
    kept: Sequence[int],
    decoder: Callable[[Sequence[int]], str],
) -> str:
    """Return the loop over the inputs from the first kept one to the last.

    The ignored ones around them are read and dropped, all before the print.
    """
    states = len(order)
    code = {state: at for at, state in enumerate(order)}
    entries = [
        None if to is None else code[to]
        for half in found.moves
        for to in (half[state] for state in order)
    ]
    # Two states' ranges up, either bit of an ignored input keeps the state.
    cells = [2 * states * (at not in kept) for at in range(kept[-1], kept[0], -1)]
    if any(cells):
        entries += [*range(states)] * 2
    values = _filled(entries)
    answers = _filled([found.answers[state] for state in order])
    closes = "]"
    for low, high in reversed([*pairwise(answers)]):
        closes += (f"<{'+' if high else '-'}>" if low != high else "") + "]"
    # The closes move the flag too, and must leave it set.
    flag = "+" if answers[0] == answers[-1] else ""
    return (
        ",<" * kept[0]
        + f">{'-' if answers[0] else '+'}>>>>{'-' * states}"
        + "".join(f">{'+' * cell}" for cell in cells)
        + f">{'+' * (states + code[found.start])}>+[<{'[-' * states}"
        + f",{'-' * _ASCII_ZERO}[<{'+' * states}>]<{decoder(values)}"
        + f"<{'+' * (states + values[0])}>{flag}>{closes}"
        + f"<]{',<' * (n - 1 - kept[-1])}<{'+' * (_ASCII_ZERO + answers[0])}."
    )


def walks(
    found: Machine,
    n: int,
    kept: Sequence[int],
    decoder: Callable[[Sequence[int]], str],
) -> list[str]:
    """Return the walk for each named order of the states, none past a byte.

    ``found`` reads the inputs in ``kept`` alone; every input is read in order.
    ``decoder`` adds the entry the top cell indexes, less the first, below it.
    """
    ignored = kept[-1] - kept[0] >= len(kept)
    if len(found.answers) * (4 if ignored else 2) > _BYTE:
        return []
    return [_walk(found, order, n, kept, decoder) for order in _orders(found)]
