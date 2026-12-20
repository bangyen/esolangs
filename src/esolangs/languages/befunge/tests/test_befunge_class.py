"""Halting in Befunge-93 is decidable: docs/proofs/weaker-classes.md.

Its cost for a fixed program: docs/proofs/halting-cost.md#befunge-93.
"""

from __future__ import annotations

import random
from itertools import count

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.exceptions import HaltError
from esolangs.languages.befunge.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.lasso import Lasso


def _halts(rows: list[str]) -> bool:
    """Decide a program without ``?``; no command takes more than three values.

    The grid and a value are finite too, but a run through all of either is long:
    the programs below have no ``p`` and no arithmetic.
    """
    machine = _Machine(rows, ScriptedIO(""))
    lasso = Lasso()
    while not machine.halted:
        state = machine.state
        stack = machine.stack
        key = state.cursor, state.grid, state.string, tuple(stack[-3:])
        if lasso.closes(key, len(stack)):
            return False
        try:
            machine.step()
        except HaltError:
            return True
    return True


@pytest.mark.medium
def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    ends = [0, 0]
    for _ in range(1500):
        rows = ["".join(rng.choices("00123!!`:\\$><v^_|#g@", k=5)) for _ in range(4)]
        ends[_halts(rows)] += 1
    assert min(ends) > 100, ends


#: Runs the one-stack machine whose table is the input: a routine's name, its code and
#: the one it goes to from its right end.  From ``_`` a 0 goes right.  Another value
#: goes down to the next routine, or at a ``^`` back to the start of its own.
ROUTINES = [
    ("next", '~"+"-#v_', "pick"),
    ("pick", "#v_", "kind"),
    ("skip", '~";"-#^_', "pick"),
    ("kind", '~:"p"-#v_$', "top"),
    ("other", ':"h"-!#v_"0"-0', "copy"),
    ("top", ":#v_", "copy"),
    ("name", '~","-#^_1-', "top"),
    ("copy", '~"1"-#v_1', "copy"),
    ("drop", '~"."-#^_', "next"),
]


def _universal() -> str:
    """Lay the routines out, each below a row that leads to its start."""
    rows = [[" "] * 80 for _ in range(2 * len(ROUTINES))]
    entry = {name: 2 * at for at, (name, _, _) in enumerate(ROUTINES)}
    # After the last table the run goes up and down forever, and an "h" ends it.
    below = {"next": "^", "other": "@"}
    for lane, (name, code, to) in enumerate(ROUTINES, 30):
        row = entry[name] + 1
        rows[row - 1][0], rows[row][: len(code) + 1] = "v", [">", *code]
        turn = code.index("_")
        if code[turn - 1] == "^":
            rows[row - 1][turn] = ">"
        else:
            rows[row + 1][turn] = below.get(name, ">")
        rows[row][lane] = "v" if entry[to] > row else "^"
        rows[entry[to]][lane] = ">"
    return "\n".join(map("".join, rows))


type _Stack = list[tuple[int, ...]]


def _table(machine: _Stack) -> str:
    """Return the states in order, with each name in unary, and the halting one."""
    entries = []
    for bit, *to in machine:
        names = ["1" * state for state in to]
        if len(to) == 1:
            entries.append(f"{bit + 1}{names[0]};")
        else:
            entries.append(f"p{names[2]},{names[0]},{names[1]},;")
    return "+" + "".join(entries) + "h;."


def _steps(machine: _Stack, cap: int) -> int | None:
    """Return the steps to the halt, or None at the ``cap``."""
    stack: list[int] = []
    state = 0
    for step in range(cap):
        if state == len(machine):
            return step
        bit, *to = machine[state]
        if len(to) == 1:
            stack.append(bit)
            state = to[0]
        else:
            state = to[stack.pop() if stack else 2]
    return None


@pytest.mark.medium
def test_one_program_runs_every_one_stack_machine() -> None:
    """A state is ``(bit, to)`` for a push, or where to go on a 0, a 1 and no bit."""
    program = _universal()
    rng = random.Random(0)
    ends = [0, 0]
    for _ in count():
        if min(ends) == 40:
            break
        size = rng.randint(2, 6)
        machine: _Stack = [
            (rng.randrange(2), *rng.choices(range(size + 1), k=rng.choice((1, 3))))
            for _ in range(size)
        ]
        steps = _steps(machine, 40)
        halts = steps is not None
        if (halts and steps < 4) or ends[halts] == 40:
            continue
        ends[halts] += 1
        # The control has a table too few.
        for copies in (41,) if steps is None else (steps + 1, steps):
            result = Language("Befunge").run(
                program,
                stdin=_table(machine) * copies + "!",
                limits=ExecutionLimits(max_steps=60_000),
            )
            if halts and copies > steps:
                assert result.error is None, machine
            else:
                assert isinstance(result.error, ExecutionBudgetError), machine
