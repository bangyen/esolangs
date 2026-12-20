"""Two-counter machines in OwO: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.owo.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)

#: The cells: the counters, how many states to pass by, two flags, the digit 0
#: and whether the program has started.
_FIRST, _SECOND, _PASS, _RUN, _TAKE, _DIGIT, _STARTED = range(7)


class _Writer:
    def __init__(self) -> None:
        self.code: list[str] = []
        self.at = 0

    def go(self, cell: int) -> None:
        """Move right, undoing what a move adds."""
        self.code.append(">-" * ((cell - self.at) % 7))
        self.at = cell

    def add(self, cell: int, count: int = 1) -> None:
        for _ in range(count):
            self.go((cell - 1) % 7)
            self.code.append(">")
            self.at = cell

    def drop(self, cell: int) -> None:
        """Take 1 off, unless the cell is 0."""
        self.go(cell)
        self.code.append("-")

    def mark(self, cell: int) -> None:
        """Begin or end what runs only if the cell is not 0, and keeps it so."""
        self.go(cell)
        self.code.append("/")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which runs through the states over and over."""
    w = _Writer()
    size = len(machine) + 1

    def unless(cell: int) -> None:
        """Set the run flag if the cell is 0."""
        w.add(_RUN)
        w.mark(cell)
        w.drop(_RUN)
        w.mark(cell)

    unless(_STARTED)
    w.mark(_RUN)
    for counter, value in zip((_FIRST, _SECOND), start, strict=True):
        w.add(counter, value)
    w.add(_DIGIT, 48)
    w.add(_STARTED)
    w.mark(_RUN)
    w.drop(_RUN)
    for state in range(size):
        unless(_PASS)
        w.drop(_PASS)
        if state == len(machine):
            w.mark(_RUN)
            w.code.append("!")
            w.mark(_RUN)
            continue
        op, arg, *to = machine[state]
        passes = [(target - state - 1) % size for target in to]
        if op == "dec":
            # ``_TAKE`` becomes 1 if the state runs and the counter is not 0.
            for cell in (_RUN, arg):
                w.mark(cell)
                w.add(_TAKE)
                w.mark(cell)
            w.drop(_TAKE)
            w.mark(_TAKE)
            w.drop(arg)
            w.add(_PASS, passes[0])
            w.drop(_RUN)
            w.mark(_TAKE)
            w.drop(_TAKE)
        w.mark(_RUN)
        if op == "inc":
            w.add(arg)
        elif op == "out":
            w.add(_DIGIT, arg)
            w.go(_DIGIT)
            w.code.append("." + "-" * arg)
        w.add(_PASS, passes[-1])
        w.mark(_RUN)
        w.drop(_RUN)
    w.go(0)
    return "".join(w.code)


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=90)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("OwO", compile_machine)
