"""Two-counter machines in 6-5: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.six_five.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.bit_steps import lower
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    check_two_numbers,
)
from tests.support.two_stacks import check_stacks

#: Add 1 and take 1 off.
_INC, _DEC = "62", "59"


def _markers(count: int) -> tuple[list[str], list[str]]:
    """Return what jumps to each of some places, and the markers to put there.

    An operand is one character, and a small letter means its capital, so some
    markers cannot be named.  Those are put in front of the next that can.
    """
    jumps: list[str] = []
    marks = [""]
    nth = 0
    while len(jumps) < count:
        nth += 1
        marks[-1] += "4"
        char = str(nth) if nth < 10 else chr(55 + nth)
        if char.upper() == char:
            jumps.append("8" + char)
            marks.append("")
    return jumps, marks


def compile_steps(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program for the machine on a tape of bits, with a marker a step."""
    steps = lower(machine, start)
    jumps, marks = _markers(len(steps) + 1)
    code = []
    for mark, (kind, arg, to) in zip(marks, steps, strict=False):
        go = jumps[to]
        if kind == "move":
            body = ("13" if arg > 0 else "3") + go
        elif kind == "write":
            body = f"7{1 - arg}{go}{_INC if arg else _DEC}{go}"
        elif kind == "test":
            body = f"70{jumps[arg]}{go}"
        else:
            digit = "6" * 8 + _INC * arg
            body = f"{digit}A{_DEC * arg}{'9' * 8}{go}"
        code.append(mark + body)
    return "".join([*code, marks[len(steps)]])


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: cells 0 and 1 are the counters, cell 2 prints."""
    jumps, marks = _markers(2 * len(machine) + 1)
    # Every state has two markers, the second for a positive counter.
    code = [_INC * start[0], "13", _INC * start[1], "3"]
    for state, (op, arg, *to) in enumerate(machine):
        there, back = ("", "") if arg == 0 else ("13", "3")
        go, *other = [jumps[2 * target] for target in to]
        code.append(marks[2 * state])
        second = marks[2 * state + 1]
        if op == "out":
            digit = "6" * 8 + _INC * arg
            code.append(f"1{digit}A{_DEC * arg}{'9' * 8}33{go}{second}")
        elif op == "inc":
            code.append(f"{there}{_INC}{back}{go}{second}")
        else:
            positive = jumps[2 * state + 1]
            code.append(f"{there}70{positive}{back}{other[0]}")
            code.append(f"{second}{_DEC}{back}{go}")
    return "".join([*code, marks[2 * len(machine)]])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("6-5", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_steps, _run, count=20, long=12)


def test_a_machine_with_many_states_jumps_past_the_small_letters() -> None:
    """The markers that small letters would name are never jumped to."""
    states = 80
    machine: Machine = [("inc", 0, state + 1) for state in range(states)]
    machine += [("dec", 0, states + 1, states + 2), ("out", 1, states)]
    assert _run(compile_machine(machine, (0, 0))) == "1" * states


def _load(code: str) -> _Machine:
    return _Machine(code, ScriptedIO(""))


@pytest.mark.medium
def test_two_numbers_grow_and_no_other() -> None:
    check_two_numbers(compile_machine, _load)


def test_a_third_number_that_grows_is_caught() -> None:
    """Control: a third cell also counts each increment, 4 / 3 of the counter."""

    def counting(machine: Machine, start: tuple[int, int]) -> str:
        return compile_machine(machine, start).replace(_INC, f"1{_INC}33{_INC}")

    with pytest.raises(AssertionError):
        check_two_numbers(counting, _load, machines=[[]])


def test_counters_on_a_tape_are_caught() -> None:
    """Control: the tape that ``compile_steps`` keeps grows with the counters."""
    with pytest.raises(AssertionError, match="values"):
        check_two_numbers(compile_steps, _load, machines=[[]])
