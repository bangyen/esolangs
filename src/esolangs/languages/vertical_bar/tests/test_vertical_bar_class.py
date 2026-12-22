"""Machines with two stacks in Vertical bar: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.vertical_bar.interpreter import _cells, _Machine
from tests.support.bit_steps import Step, lower
from tests.support.counter_machine import GROW, REPORTING, Machine, check_endless
from tests.support.two_stacks import check_stacks

#: A step's commands down its column, by kind, before the turn into its row.
#: The pointer rests on the spare cell right of the simulated one.
_BODY = {
    "move": {1: ">>", -1: "<<"},
    "write": {0: "<0>", 1: "<1>"},
}


def compile_steps(steps: list[Step]) -> str:
    """Return a grid that runs ``steps`` and then loops without changing the tape.

    Step ``i`` is a column, entered from the top going down.  A way out turns left
    into a row of its own, up a lane of its own, right along a row of its own, and
    down into the next step's column.  A turn is ``?`` on a spare cell set to 1.
    The column sets it back to 0 at once, so the ways that come down from above
    pass the ``?`` of each later join.  Past the last step a column runs down
    forever and wraps.
    """
    size = len(steps)
    ways: list[tuple[int, int, int]] = []  # (row, column it turns up at, step)
    halt = 1 + 3 * size
    exits = sum(2 if kind == "test" else 1 for kind, *_ in steps)
    width, top = halt + 2 + exits, 2 + 2 * exits
    grid = [[" "] * width for _ in range(top + 5 * size)]

    def column(step: int) -> int:
        return halt if step >= size else 3 + 3 * step

    def leave(row: int, step: int) -> None:
        ways.append((row, halt + 1 + len(ways), step))

    for at, (kind, arg, to) in enumerate(steps):
        x, y = column(at), top + 5 * at
        if kind == "test":
            # One: left at once, back onto the spare cell, set it.
            body = "<?>1?"
            grid[y + 1][x - 1], grid[y + 1][x - 2] = ">", "1"
            leave(y + 1, arg)
            leave(y + 4, to)
        else:
            body = _BODY[kind][arg] + "1?"
            leave(y + len(body) - 1, to)
        for dy, command in enumerate(body):
            grid[y + dy][x] = command
    # The run starts on the top right going right: move onto the spare cell.
    grid[0][width - 1], grid[0][0] = ">", "1"
    grid[0][column(0)], grid[1][column(0)] = "?", "0"
    for nth, (row, lane, step) in enumerate(ways):
        join = 2 + 2 * nth
        grid[row][lane] = grid[join][lane] = grid[join][column(step)] = "?"
        grid[join + 1][column(step)] = "0"
    return "\n".join("".join(row) for row in grid)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which leaves the stacks on the even cells of the tape."""
    return compile_steps(lower(machine[:-REPORTING], start))


def _stacks(code: str, budget: int = 50_000_000) -> str:
    """Run to the first repeated configuration; return the two stacks."""
    machine = _Machine(code)
    for _ in range(budget):
        if machine.halted:
            break
        machine.step()
    assert machine.halted
    pointer, left = machine._state[3], machine._state[4]
    first = pointer - len(_cells(left))
    ones = {first + i for i, bit in enumerate(machine.memory) if bit}
    stacks = ["", ""]
    for which in (0, 1):
        at = 4 + which
        while 2 * at in ones:
            stacks[which] += str(int(2 * (at + 2) in ones))
            at += 4
    return " ".join(stacks)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Vertical bar", compile_machine, plain=GROW, output=None)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine, _stacks, count=8, long=6, final=lambda a, b: f"{a} {b}"
    )
