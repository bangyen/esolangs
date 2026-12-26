"""Two-counter machines in Suffolk: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.suffolk.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    GROW,
    Machine,
    check_compiler,
    check_endless,
    check_two_numbers,
)

#: The cells: the counters, four for working, a 1, and whether it has started.
_WORK = range(2, 6)
_ONE, _STARTED, _FLAGS = 6, 7, 8


def _take(*cells: int) -> str:
    """Add the cells to the register."""
    return "".join(">" * cell + "<" for cell in cells)


def _put(cell: int) -> str:
    """Add 1 less the register to the cell, and clear the register."""
    return ">" * cell + "!"


def _set(cell: int, *minus: int) -> str:
    """Make the cell 1 less the others, or 0 if that is negative."""
    # x becomes x + 1 - x, and then 1 + 1 - 2.
    zero = _take(cell) + _put(cell) + _take(cell, cell) + _put(cell)
    return zero + _take(*minus) + _put(cell)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which runs through the states over and over.

    A state's flag is 1 if it is next; the halting state's flag is never cleared.
    """
    code = [_set(_ONE)]
    # The first pass only: add 1 less the started flag.
    for cell, value in enumerate(start):
        code.append((_take(_STARTED) + _put(cell)) * value)
    code += [_take(_STARTED), _put(_FLAGS), _set(_STARTED)]
    not_run, empty, full, act = _WORK
    for state, (op, arg, *to) in enumerate(machine):
        flag = _FLAGS + state
        go, *other = [_FLAGS + target for target in to]
        code += [_set(not_run, flag), _take(flag, _ONE), _put(flag)]
        if op == "dec":
            code += [_set(empty, arg), _set(full, empty)]
            code += [_set(act, not_run, empty), _take(act, _ONE), _put(arg)]
            # ``empty`` is done with, so it holds the complement.
            code += [_set(act, not_run, full), _set(full, act)]
            code += [_take(full), _put(other[0]), _set(act, not_run, empty)]
            code += [_set(empty, act), _take(empty), _put(go)]
        else:
            if op == "out":
                code += [_set(act, not_run), _take(act) * (49 + arg), "."]
                code.append(_put(full))
            else:
                code += [_take(not_run), _put(arg)]
            code += [_take(not_run), _put(go)]
    return "".join(code)


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=60)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Suffolk", compile_machine, plain=GROW)


class _Values(_Machine):
    @property
    def memory(self) -> list[int]:
        """The accumulator and the cells."""
        return [self.acc, *self.tape]


def _load(code: str) -> _Values:
    return _Values(code, ScriptedIO(""))


@pytest.mark.medium
def test_two_numbers_grow_and_no_other() -> None:
    check_two_numbers(compile_machine, _load)


def test_a_read_adds_up_to_a_constant() -> None:
    """``,`` adds a character's code, so the accumulator is not at most ``t^2``.

    docs/proofs/efficiency.md bounds it by ``t^2 + 1,114,111 t``.
    """
    machine = _Values(",.", ScriptedIO("1"))
    machine.step()
    assert machine.acc == ord("1") > 1**2
    assert machine.acc <= 1**2 + 1_114_111 * 1
