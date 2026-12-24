"""Painfuck that runs a state machine over its inputs.

One loop reads every input (:mod:`esolangs.generation.machine` finds the
machine): a read 1 adds the state count to the state, nested loops then count
it down, adding the move table's steps into a spare cell.  Two adjacent ones
at n=12: 631 -> 74 chars.
"""

from collections.abc import Sequence
from itertools import groupby, pairwise

from esolangs.generation.machine import Machine
from esolangs.generation.tape_walk import walks

#: The count of inputs, the next state, the state and the input read: the
#: shortest of the 24 orders.
_COUNT, _SPARE, _STATE, _BIT = range(4)


def _go(at: int, to: int) -> str:
    """Move from cell ``at`` to ``to``: ``r`` is two right, ``l`` one left."""
    if to < at:
        return "l" * (at - to)
    return "r" * ((to - at + 1) // 2) + "l" * ((to - at) % 2)


def _add(amount: int) -> str:
    """Add ``amount``: ``p`` adds two and ``s`` takes one off."""
    if amount < 0:
        return "s" * -amount
    return "p" * ((amount + 1) // 2) + "s" * (amount % 2)


def _rungs(values: Sequence[int | None], index: int, into: int) -> str:
    """Add ``values[index's]`` to the cell ``into``, zeroing ``index``.

    An unreached entry repeats the one before it, which costs nothing.
    """
    last = next((int(v) for v in values if v is not None), 0)
    filled = [last := last if v is None else int(v) for v in values]

    def add(amount: int) -> str:
        if not amount:
            return ""
        return _go(index, into) + _add(amount) + _go(into, index)

    steps = [b - a for a, b in pairwise(filled)]
    while steps and not steps[-1]:
        steps.pop()
    rungs = "".join("as" + add(step) for step in steps)
    return add(filled[0]) + rungs + "z" + "b" * len(steps)


def _loop(found: Machine) -> str:
    """Return the loop over as many inputs as the count cell holds."""
    take = (
        _go(_COUNT, _BIT)
        + "ias"
        + _go(_BIT, _STATE)
        + _add(len(found.answers))
        + _go(_STATE, _BIT)
        + "b"
        + _go(_BIT, _STATE)
    )
    move = _rungs([*found.moves[0], *found.moves[1]], _STATE, _SPARE)
    keep = (
        _go(_STATE, _SPARE)
        + "as"
        + _go(_SPARE, _STATE)
        + "ps"
        + _go(_STATE, _SPARE)
        + "b"
        + _go(_SPARE, _COUNT)
    )
    return f"a{take}{move}{keep}sb"


def _program(found: Machine, used: set[int], n: int) -> str:
    """Loop over each run of ``used`` inputs, reading the others between."""
    parts = []
    for moved, run in groupby(range(n), used.__contains__):
        length = len(list(run))
        if moved:
            parts.append(_add(length) + _loop(found))
        else:
            # The next read, if any, overwrites the dropped bit.
            parts.append(
                _go(_COUNT, _BIT) + "i" * length + "z" + _go(_BIT, _COUNT),
            )
    # The spare cell is zero after the last pass, so it holds the answer.
    answer = (
        _go(_COUNT, _STATE)
        + _rungs(found.answers, _STATE, _SPARE)
        + _go(_STATE, _SPARE)
        + "o"
    )
    return "".join(parts) + answer


def walk_programs(table: str, n: int) -> list[str]:
    """Return the walking programs, unrotated; empty past the state limit."""
    return [_program(found, used, n) for found, used in walks(table, n)]
