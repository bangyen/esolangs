"""Two-counter machines as one-tape machines of bits, for languages that jump.

A program is a list of steps, run from step 0; going past the last one halts.
``("move", d, j)`` moves the head by ``d``, 1 or -1.  ``("write", bit, j)``
writes, which always changes the cell.  ``("test", j, k)`` goes to ``j`` on a 1
and ``k`` on a 0.  ``("out", digit, j)`` prints.  The tape starts all 0.

Counter 0 is a row of 1s on cells 2, 4, 6, ..., counter 1 on cells 3, 5, 7, ....
Cells 0 and 1 stay 0, and the head rests on cell 0.  A stack of
:mod:`tests.support.two_stacks` has items on cells 4, 8, 12, ... or 5, 9, 13, ...,
each a 1 and the bit two cells on.
"""

from __future__ import annotations

from collections.abc import Sequence

from tests.support.counter_machine import Machine

type Step = tuple[str, int, int]


def lower(machine: Machine, start: Sequence[int]) -> list[Step]:
    """Return the machine's steps, after steps that write ``start``."""
    steps: list[Step] = []
    # Where each state's steps begin, and the jumps that still name a state.
    begins: list[int] = []
    jumps: list[tuple[int, int, int]] = []

    def add(kind: str, arg: int) -> None:
        steps.append((kind, arg, len(steps) + 1))

    def go(cells: int) -> None:
        for _ in range(abs(cells)):
            add("move", 1 if cells > 0 else -1)

    def seek(step: int) -> None:
        """Move by ``step`` until the cell is 0."""
        at = len(steps)
        steps.append(("test", at + 1, at + 2 + abs(step)))
        go(step)
        steps.append(("test", at + 1, at + 2 + abs(step)))

    def enter(state: int) -> None:
        """Go to a state from cell 0, which reads 0."""
        jumps.append((len(steps), 1, state))
        jumps.append((len(steps), 2, state))
        steps.append(("test", 0, 0))

    for counter, value in enumerate(start):
        go(2 + counter)
        for _ in range(value):
            add("write", 1)
            go(2)
        go(-2 * value - 2 - counter)
    enter(0)
    for op, arg, *to in machine:
        begins.append(len(steps))
        if op == "out":
            add("out", arg)
            enter(to[0])
            continue
        if op == "push":
            go(4 + arg)
            seek(4)
            add("write", 1)
            go(2)
            if to[1]:
                add("write", 1)
            go(-6)
            seek(-4)
            go(-arg)
            enter(to[0])
            continue
        if op == "pop":
            go(4 + arg)
            at = len(steps)
            steps.append(("test", at + 1 + 5 + arg, at + 1))
            go(-4 - arg)
            enter(to[2])
            seek(4)
            go(-4)
            add("write", 0)
            go(2)
            at = len(steps)
            steps.append(("test", 0, 0))
            for bit, state in ((1, to[0]), (0, to[1])):
                if bit:
                    add("write", 0)
                else:
                    steps[at] = ("test", at + 1, len(steps))
                go(-6)
                seek(-4)
                go(-arg)
                enter(state)
            continue
        go(2 + arg)
        if op == "dec":
            at = len(steps)
            steps.append(("test", at + 1 + 3 + arg, at + 1))
            go(-2 - arg)
            enter(to[1])
        seek(2)
        if op == "inc":
            add("write", 1)
        else:
            go(-2)
            add("write", 0)
        go(-2)
        seek(-2)
        go(-arg)
        enter(to[0])
    begins.append(len(steps))
    for at, place, state in jumps:
        kind, one, zero = steps[at]
        targets = [one, zero]
        targets[place - 1] = begins[state]
        steps[at] = (kind, targets[0], targets[1])
    return steps


def simulate(steps: list[Step], cap: int) -> str | None:
    """Return what the steps print, or None if they still run at ``cap``."""
    ones: set[int] = set()
    at = head = 0
    out = ""
    for _ in range(cap):
        if at == len(steps):
            return out
        kind, arg, to = steps[at]
        at = to
        if kind == "move":
            head += arg
        elif kind == "write":
            (ones.add if arg else ones.discard)(head)
        elif kind == "out":
            out += str(arg)
        elif head in ones:
            at = arg
    return None
