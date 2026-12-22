"""Jumpless Language runs two-counter machines: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import random

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.jumpless_language.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import DOUBLE, SPIN, Machine, _random

#: One step of the machine, then a copy of itself, its Halt too, over its Halt.
#: Cell 1 is the state's row R, relative; cells 2 and 3 are the heads; cell 4
#: is scratch.  ``|||+0`` at R reads the head's cell: the zero marker Z at an
#: empty counter, an unwritten absolute 0 otherwise, so R + that is the row's
#: half for the test's outcome.  Its cells give the head, the head's change,
#: the change to R, and what to add to the copy's length: -11 only at the halt.
_STEP = [
    "Move *0",
    "Move |*1",
    "Set *4 *0",
    "Set *4 |||+0",
    "Set *4 |*1",
    "Move |*4",
    "Set |+1 |+2",
    "Set *1 |+3",
    "Argument +1 *3 |+4",
    "Copy +1 -9 11",
    "Halt",
]
#: The rows' spacing, the zero half's offset, and the first counter cell.
_ROW, _ZERO, _BASE = 10, 5, 10


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return a program that runs ``machine`` from ``start`` and halts with it.

    Counter c is at cell ``_BASE + c + 2 * value``, the head in cell 2 + c; the
    two counters interleave, and only ``_BASE`` and ``_BASE + 1`` are written.
    """

    def row(state: int) -> int:
        return -_ROW * (state + 1)

    lines = [
        "Toggle *1",
        f"Set *1 {row(0)}",
        f"Set *2 *{_BASE + 2 * start[0]}",
        f"Set *3 *{_BASE + 1 + 2 * start[1]}",
        f"Set *{_BASE} *{_ZERO}",
        f"Set *{_BASE + 1} *{_ZERO}",
    ]

    def half(at: int, head: int, change: int, go: int, length: int) -> None:
        for offset, value in ((1, f"*{head}"), (2, change), (3, go), (4, length)):
            cell = at + offset
            if isinstance(value, int):
                lines.extend((f"Toggle *{cell}", f"Set *{cell} {value:+d}"))
            else:
                lines.append(f"Set *{cell} {value}")

    halt = len(machine)
    for state, (op, counter, *to) in [*enumerate(machine), (halt, ("halt", 0))]:
        r, head = row(state), 2 + counter
        lines.append(f"Set *{r} *{head}")
        if op == "halt":
            for at in (r, r + _ZERO):
                half(at, head, 0, 0, -len(_STEP))
            continue
        go = [row(min(j, halt)) - r for j in to]
        if op == "inc":
            for at in (r, r + _ZERO):
                half(at, head, 2, go[0], 0)
        else:
            half(r, head, -2, go[0], 0)
            half(r + _ZERO, head, 0, go[1], 0)
    return "\n".join([*lines, *_STEP])


def _counters(machine: Machine, start: tuple[int, int], cap: int) -> tuple[int, ...]:
    a, state = list(start), 0
    for _ in range(cap):
        if state >= len(machine):
            return tuple(a)
        op, counter, *to = machine[state]
        taken = op == "dec" and not a[counter]
        if not taken:
            a[counter] += 1 if op == "inc" else -1
        state = to[taken]
    return ()


def _run(machine: Machine, start: tuple[int, int]) -> tuple[int, ...]:
    """Run to the halt; read the counters off their heads."""
    run = _Machine(compile_machine(machine, start), ScriptedIO(""))
    for _ in range(10**6):
        if run.halted:
            heads = (run.memory[2], run.memory[3])
            assert all(absolute for _, absolute in heads)
            return tuple((value - _BASE - c) // 2 for c, (value, _) in enumerate(heads))
        run.step()
    raise AssertionError("still running")


@pytest.mark.medium
def test_machines_agree_with_a_simulator() -> None:
    rng = random.Random(0)
    cases = [(DOUBLE, (12, 0)), *(_random(rng) for _ in range(300))]
    halted = moved = 0
    for machine, start in cases:
        if not (expected := _counters(machine, start, 300)):
            continue
        halted += 1
        assert _run(machine, start) == expected, (machine, start)
        moved += _counters(machine, (start[0] + 1, start[1]), 300) != expected
    assert halted > 100
    assert moved > 30


def test_a_machine_that_never_halts_runs_forever() -> None:
    result = Language("Jumpless Language").run(
        compile_machine(SPIN, (2, 0)), limits=ExecutionLimits(max_steps=200_000)
    )
    assert isinstance(result.error, ExecutionBudgetError), result
