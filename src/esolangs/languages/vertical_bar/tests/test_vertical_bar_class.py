"""Machines with two stacks in Vertical bar: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.vertical_bar.interpreter import _cells, _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.bit_steps import Step, lower
from tests.support.counter_machine import GROW, REPORTING, Machine, check_endless
from tests.support.two_stacks import check_stacks, reversal

#: A step's commands down its column, by kind, before the turn into its row.
#: The pointer rests on the spare cell right of the simulated one.
_BODY = {
    "move": {1: ">>", -1: "<<"},
    "write": {0: "<0>", 1: "<1>"},
}


def compile_steps(steps: list[Step]) -> str:
    """Return :func:`_drawn` with each blank filled: row 0's, which the start runs
    over a 1 to the first step's column, with ``1``, the others with ``?``."""
    rows = _drawn(steps).split("\n")
    start = rows[0].index("?")
    rows[0] = rows[0][0] + rows[0][1:start].replace(" ", "1") + rows[0][start:]
    return "\n".join(rows).replace(" ", "?")


def _drawn(steps: list[Step]) -> str:
    """Return a grid that runs ``steps`` and then loops without changing the tape.

    Step ``i`` is a column, entered from the top going down.  A way out turns left
    into a row of its own, up a lane of its own, right along a row of its own, and
    down into the next step's column.  A turn is ``?`` on a spare cell set to 1
    the cell before, and the cell after it sets the spare cell back to 0, so every
    straight run crosses the others over a 0, and a blank that ``?`` fills does
    nothing.  Past the last step a column runs down forever and wraps.
    """
    size = len(steps)
    ways: list[tuple[int, int, int]] = []  # (row, column it turns up at, step)
    # Two columns past the last step's, so the 1 left of its join's ``?`` is not
    # in that step's column.
    halt = 2 + 3 * size
    exits = sum(2 if kind == "test" else 1 for kind, *_ in steps)
    # Lanes two columns apart: the column right of each holds its row's 1.
    width, top = halt + 2 + 2 * exits, 2 + 2 * exits
    grid = [[" "] * width for _ in range(top + 5 * size)]

    def column(step: int) -> int:
        return halt if step >= size else 3 + 3 * step

    def leave(row: int, step: int) -> None:
        ways.append((row, halt + 1 + 2 * len(ways), step))

    for at, (kind, arg, to) in enumerate(steps):
        x, y = column(at), top + 5 * at
        if kind == "test":
            # One: left at once, back onto the spare cell, which is 0.
            body = "<?>1?"
            grid[y + 1][x - 1], grid[y + 1][x - 2] = ">", "0"
            leave(y + 1, arg)
            leave(y + 4, to)
            grid[y + 4][x - 1] = "0"
        else:
            body = _BODY[kind][arg] + "1?"
            leave(y + len(body) - 1, to)
            grid[y + len(body) - 1][x - 1] = "0"
        for dy, command in enumerate(body):
            grid[y + dy][x] = command
    # The run starts on the top right going right: move onto the spare cell.
    grid[0][width - 1], grid[0][0] = ">", "1"
    grid[0][column(0)], grid[1][column(0)] = "?", "0"
    for nth, (row, lane, step) in enumerate(ways):
        join = 2 + 2 * nth
        grid[row][lane + 1], grid[row][lane], grid[row - 1][lane] = "1", "?", "0"
        grid[join + 1][lane], grid[join][lane], grid[join][lane + 1] = "1", "?", "0"
        grid[join][column(step) - 1], grid[join][column(step)] = "1", "?"
        grid[join + 1][column(step)] = "0"
    return "\n".join("".join(row) for row in grid)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which leaves the stacks on the even cells of the tape."""
    return compile_steps(lower(machine[:-REPORTING], start))


def _stacks(code: str) -> str:
    """Run to the first repeated configuration, as ``run`` does; return the stacks.

    :func:`test_a_filled_construction_stops_where_stepping_does` holds
    :meth:`_Machine.finish` to stepping on these grids.
    """
    machine = _Machine(code)
    machine.finish()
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


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine, _stacks, count=8, long=6, final=lambda a, b: f"{a} {b}"
    )


def test_a_filled_construction_stops_where_stepping_does() -> None:
    """On a grid that is nearly all ``?``, ``finish`` is stepping's first repeat."""
    code = compile_machine([*reversal("1"), *[("out", 0, 0)] * REPORTING], (0, 0))
    assert code.count("?") > 0.99 * len(code)
    stepped, ran = _Machine(code, ScriptedIO()), _Machine(code, ScriptedIO())
    while not stepped.halted:
        stepped.step()
    ran.finish()
    assert (ran._state, ran.io.getvalue()) == (stepped._state, stepped.io.getvalue())


def test_every_filler_is_one_the_dataflow_proves_inert() -> None:
    """The fillers are those :func:`.fill.fill_blanks` proves do nothing."""
    from esolangs.languages.vertical_bar.fill import fill_blanks

    steps: list[Step] = [
        ("move", 1, 1),
        ("write", 1, 2),
        ("test", 0, 3),
        ("write", 0, 4),
        ("move", -1, 0),
    ]
    assert fill_blanks(_drawn(steps)) == compile_steps(steps)
