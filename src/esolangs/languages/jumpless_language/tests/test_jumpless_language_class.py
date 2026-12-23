"""Jumpless Language runs two-counter machines and two stacks: docs/proofs/."""

from __future__ import annotations

import random

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.jumpless_language.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import DOUBLE, SPIN, Machine, _random
from tests.support.two_stacks import check_stacks, extra_steps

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


#: The step for stacks of bits: as ``_STEP``, and it writes a code at the head.
#: The pointer's cell holds what a pop sees: 0, 7 or 14 for a 1, a 0 or none, so
#: a row has three halves, 7 cells apart.
_STACK_STEP = [
    *_STEP[:7],
    "Set ||+5 |+6",
    "Set *1 |+3",
    "Argument +1 *3 |+4",
    "Copy +1 -10 12",
    "Halt",
]
_CODES = {1: 0, 0: 7, None: 14}
_STACK_ROW = 21


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return a program that runs a machine on two stacks of bits and halts.

    Stack c's top is where cell 2 + c points, among cells ``_BASE + c + 2i``;
    ``_BASE + c`` holds the code for none.  A row's last two cells say where to
    write and what: a push writes its bit at the new top, a pop the scratch cell 7.
    """
    assert start == (0, 0)

    def row(state: int) -> int:
        return -_STACK_ROW * (state + 1)

    lines = [
        "Toggle *1",
        f"Set *1 {row(0)}",
        "Set *2 *10",
        "Set *3 *11",
        f"Set *{_BASE} *{_CODES[None]}",
        f"Set *{_BASE + 1} *{_CODES[None]}",
        "Set *6 *7",
    ]

    def half(at: int, fields: tuple) -> None:
        for offset, value in enumerate(fields, 1):
            cell = at + offset
            if isinstance(value, int):
                lines.extend((f"Toggle *{cell}", f"Set *{cell} {value:+d}"))
            else:
                lines.append(f"Set *{cell} {value}")

    # Reporting states print, so this compiler halts at the first of them.
    end = next((k for k, (op, *_) in enumerate(machine) if op == "out"), len(machine))
    for state, (op, stack, *to) in [*enumerate(machine[:end]), (end, ("halt", 0))]:
        r, head = row(state), f"*{2 + stack}"
        lines.append(f"Set *{r} {head}")
        go = [row(min(j, end)) - r for j in to]
        for seen, offset in _CODES.items():
            if op == "halt":
                fields = (head, 0, 0, -len(_STACK_STEP), "*6", "*0")
            elif op == "push":
                fields = (head, 2, go[0], 0, head, f"*{_CODES[to[1]]}")
            else:
                pick = go[2] if seen is None else go[1 - seen]
                fields = (head, 0 if seen is None else -2, pick, 0, "*6", "*0")
            half(r + offset, fields)
    return "\n".join([*lines, *_STACK_STEP])


def _stacks(program: str) -> str:
    """Run to the halt; return both stacks, top first, as the simulator's check does."""
    run = _Machine(program, ScriptedIO(""))
    for _ in range(10**7):
        if run.halted:
            bits = {code: str(bit) for bit, code in _CODES.items() if bit is not None}
            shown = ""
            for c in (0, 1):
                top = run.memory[2 + c][0]
                cells = range(top, _BASE + c, -2)
                # A 1 is code 0, which the machine stores as an unwritten cell.
                shown += "".join(bits[run.memory.get(k, (0, True))[0]] for k in cells)
            return shown
        run.step()
    raise AssertionError("still running")


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _stacks, final=lambda a, b: a[::-1] + b[::-1])


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "Jumpless Language", final=True)
    assert second == 2 * first
