"""Brainfuck that runs a state machine over its inputs.

Any language with a byte tape and these loops writes the same text
(:mod:`esolangs.generation.machine` finds the machine).
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from itertools import groupby, pairwise

from esolangs.generation.machine import STATES, Machine, machine
from esolangs.generation.projection import essential_inputs, read_at


def _go(at: int, to: int) -> str:
    """Move the pointer from cell ``at`` to cell ``to``."""
    return ">" * (to - at) + "<" * (at - to)


def _rungs(values: list[int], index: int, into: int, *, flat: bool = False) -> str:
    """Add ``values[index's]`` to the cell ``into``, draining ``index``.

    Each nested loop takes one off the index and adds the next difference.
    The pointer starts and ends on ``index``.  ``flat`` keeps every rung and
    no ``[-]``, so the loops' closers are adjacent and see only zero.
    """

    def add(amount: int) -> str:
        sign = "+" if amount > 0 else "-"
        return _go(index, into) + sign * abs(amount) + _go(into, index)

    steps = [b - a for a, b in pairwise(values)]
    while not flat and steps and not steps[-1]:
        steps.pop()
    rungs = "".join("[-" + add(step) for step in steps)
    drain = "" if flat else "[-]"
    return add(values[0]) + rungs + drain + "]" * len(steps)


def walk_loop(found: Machine, read: str = ",>++++++[<-------->-]<") -> str:
    """Return brainfuck that runs a state machine, one pass an input.

    The cells are the answer, the byte, the next state, the state and a count
    of the inputs; the pointer starts and ends on the count.  ``read`` leaves
    0 or 1 in the byte, by default the byte less "0", counted off with the next
    state's cell, and the pointer there.  A read 1 adds
    the state count to the state, and so picks the second row of moves.
    """
    _, byte, spare, state, count = range(5)
    states = len(found.answers)
    pick = f"[{_go(byte, state)}{'+' * states}{_go(state, byte)}-]"
    moves = _filled([*found.moves[0], *found.moves[1]])
    move = _rungs(moves, state, spare)
    keep = f"[{_go(spare, state)}+{_go(state, spare)}-]"
    body = (
        _go(count, byte)
        + read
        + pick
        + _go(byte, state)
        + move
        + _go(state, spare)
        + keep
        + _go(spare, count)
        + "-"
    )
    return f"[{body}]"


def walk_passes(found: Machine, used: set[int], n: int, *, drop: str = "") -> str:
    """Return a loop for each run of ``used`` inputs, the others read between.

    The count is set here, so the pointer starts and ends on it and it is 0.
    An ignored byte goes to the byte's cell, where ``drop`` is run on it.
    """
    byte, count = 1, 4
    parts = []
    for moved, run in groupby(range(n), used.__contains__):
        length = len(list(run))
        if moved:
            parts.append("+" * length + walk_loop(found))
        else:
            reads = "," * length + drop
            parts.append(_go(count, byte) + reads + _go(byte, count))
    return "".join(parts)


def walks(
    table: str, n: int, states: int = STATES
) -> Iterator[tuple[Machine, set[int]]]:
    """Yield a machine for ``table`` and the inputs it moves on.

    The first moves on every input.  An ignored one can cost the finder many
    states, or all it has (two adjacent ones after an ignored input), so a
    second moves on the essential inputs alone: the walk reads the others and
    drops them.
    """
    if found := machine(table, states):
        yield found, set(range(n))
    used = essential_inputs(table, n)
    if 0 < len(used) < n and (found := machine(read_at(table, used, n), states)):
        yield found, set(used)


def unbroken_walks(table: str, n: int) -> list[tuple[Machine, set[int]]]:
    """Return the :func:`walks` whose ignored inputs are all before or after them."""
    return [
        (found, used)
        for found, used in walks(table, n)
        if len(used) == max(used) - min(used) + 1
    ]


def walk_answer(found: Machine) -> str:
    """Add the final state's answer to the answer cell, and end there."""
    out, state, count = 0, 3, 4
    add = _rungs(_filled(found.answers), state, out)
    return _go(count, state) + add + _go(state, out)


def _filled(values: Sequence[int | None]) -> list[int]:
    """Repeat the entry before an unreached one, which costs no rung."""
    last = next((int(v) for v in values if v is not None), 0)
    return [last := last if value is None else int(value) for value in values]


def cancelled(code: str) -> str:
    """Drop adjacent ``<>`` and ``><`` pairs, which move nowhere."""
    while (shorter := code.replace("<>", "").replace("><", "")) != code:
        code = shorter
    return code
