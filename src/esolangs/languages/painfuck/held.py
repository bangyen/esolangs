"""Painfuck that reads every input first, then walks a state machine over them.

:mod:`.walk` takes the inputs in order, so two numbers in halves cost it a state
a value of the first.  Held on the tape, the halves lie in step.  A cell is
unbounded, so twice the state is added to the next input, and one run of
loops counts both down: n=12 a shared bit, 1,069 -> 114 chars.
"""

from __future__ import annotations

from collections.abc import Iterator

from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import essential_inputs, named_orders, read_at
from esolangs.languages.painfuck.walk import _add, _go, _rungs


def held_walks(table: str, n: int) -> Iterator[str]:
    """Yield walks of ``table`` in each named order but the one it is read in."""
    used = essential_inputs(table, n)
    if len(used) < 2:
        return
    _, step, back, step_back = named_orders(used)
    # The inputs' cells from 0, walked rightward or from the last leftward.
    for order, cells, way in ((step, step, 1), (step_back, step, -1), (back, used, -1)):
        if found := machine(read_at(table, order, n)):
            reads = _reads(cells, n, way)
            yield min((reads + _walk(form, way) for form in numberings(found)), key=len)


def _reads(cells: list[int], n: int, way: int) -> str:
    """Read each input into its cell, and stop on the second one walked."""
    text = []
    at = 0
    read = sorted(cells)
    for place in range(read[-1] + 1):
        # An ignored input goes where the next one will overwrite it.
        to = cells.index(next(i for i in read if i >= place))
        # The first half fills every second cell, so a loop finds its start.
        move = _go(at, to)
        if to < at:
            move = min(move, "allb" + _go(-2, to), key=len)
        # Two more than the bit, so that the loops stop on none of them.
        text.append(move + ("ip" if place in read else "i"))
        at = to
    end = len(cells)
    if ignored := n - 1 - read[-1]:
        text.append(_go(at, end) + "i" * ignored + "z" + _go(end, at))
    if way < 0:
        text.append(_go(at, end - 2))
    else:
        # The last input is in an odd cell, and all of those are filled.
        text.append(min(_go(at, 1), "allb" + _go(-1, 1), key=len))
    return "".join(text)


def _walk(found: Machine, way: int) -> str:
    """Walk from the first input's neighbour, one step ``way`` an input.

    The next input is tested before the state is added to it, so the loop stops
    past the last one, whose own countdown adds the answer.
    """
    index = _go(way, 0) + "ss"
    pairs = [move[state] for state in range(len(found.answers)) for move in found.moves]
    targets = [None if to is None else 2 * to for to in pairs]
    answers = [None if to is None else found.answers[to] for to in pairs]
    start = _go(way, 0) + _add(2 * found.start) + _go(0, way) if found.start else ""
    step = index + _rungs(targets, 0, way) + _go(0, 2 * way)
    return f"{start}a{step}b{index}{_rungs(answers, 0, way)}{_go(0, way)}o"
