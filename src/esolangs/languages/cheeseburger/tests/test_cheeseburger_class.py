"""Machines with two stacks in cheeseburger: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.cheeseburger.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import (
    DOUBLE,
    SPIN,
    Machine,
    check_compiler,
    check_endless,
    reporting,
    simulate,
)
from tests.support.two_stacks import as_stacks, check_stacks

#: Cell 0 stays 0, so ``~0 b`` clears the cell that cell b names.  Cells 1 to 3 last
#: from pass to pass: the state's row and the two tops, as distances.
_STATE, _TOPS = 1, (2, 3)
#: The row's copy: the next state for no bit, a 0 and a 1, the cell with the bit
#: seen, the bit to push, the character to print, and each stack's new top.
_ROW, _SEEN, _BIT, _OUT, _NEW = 4, 7, 8, 9, (10, 11)
_FIELDS = 8
_BITS = (12, 13)
_PUSHED, _POPPED = 14, 15
#: A pointer that is computed, and two that hold only what the program counts up to.
_AT, _FROM, _TO = 16, 17, 18
_TABLE = 19
#: What the halting state prints on every pass.
_HALT = "."


class _Pass:
    """The lines of one pass."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def add(self, cell: int, count: int) -> None:
        self.lines += [f"+{cell}"] * count

    def through(self, line: str, **cells: int) -> None:
        """Run ``line`` with a pointer to each cell, and leave the pointers at 0.

        A pointer counts up to its own address and then clears itself.
        """
        own = {"source": _FROM, "target": _TO}
        for name, cell in cells.items():
            self.add(own[name], cell)
        self.lines.append(line)
        for name, cell in cells.items():
            self.add(own[name], own[name] - cell)
            self.lines.append(f"~0 {own[name]}")

    def clear(self, cell: int) -> None:
        self.through(f"~0 {_TO}", target=cell)

    def copy(self, source: int, target: int, plus: int = 0) -> None:
        """Set a cell to another one and a constant."""
        self.through(f"~{_FROM} {_TO}", source=source, target=target)
        self.add(target, plus)

    def load(self, pointer: int, target: int) -> None:
        """Set ``target`` to the cell that ``pointer`` names."""
        self.through(f"~{pointer} {_TO}", target=target)

    def store(self, source: int, pointer: int) -> None:
        """Set the cell that ``pointer`` names to ``source``."""
        self.through(f"~{_FROM} {pointer}", source=source)


def _row(machine: Machine, state: int) -> list[int]:
    """Return a state's fields.  A bit is 1 for a 0 and 2 for a 1; 0 is the bottom."""
    new = list(_TOPS)
    if state == len(machine):
        return [_FIELDS * state] * 3 + [_BITS[0], 0, ord(_HALT), *new]
    op, arg, *to = machine[state]
    seen, bit, shown = _BITS[0], 0, 0
    go = [to[0]] * 3
    if op == "push":
        bit = 1 + to[1]
        new[arg] = _PUSHED
    elif op == "pop":
        seen = _BITS[arg]
        new[arg] = _POPPED
        go = [to[2], to[1], to[0]]
    else:
        shown = ord(str(arg))
    return [*(_FIELDS * j for j in go), seen, bit, shown, *new]


def compile_stacks(machine: Machine, start: tuple[int, int] = (0, 0)) -> str:
    """Return a program whose every pass is one step, printing one character.

    It is NUL for a state that prints nothing, and ``_HALT`` from the halt on.
    """
    assert start == (0, 0)
    table = [n for state in range(len(machine) + 1) for n in _row(machine, state)]
    # Stack c's nodes are at heap + 2c + 4i: the top below, as a distance, and the bit.
    heap = _TABLE + len(table)
    code = _Pass()

    code.clear(_AT)
    code.add(_AT, _TABLE)
    for at, value in enumerate(table, _TABLE):
        code.lines.append(f"~0 {_AT}")
        code.add(_AT, 1)
        code.add(at, value)

    code.copy(_STATE, _AT, _TABLE)
    code.add(_TO, _ROW)
    for _ in range(_FIELDS):
        code.lines.append(f"~{_AT} {_TO}")
        code.add(_AT, 1)
        code.add(_TO, 1)
    code.add(_TO, _TO - _ROW - _FIELDS)
    code.lines.append(f"~0 {_TO}")
    code.through(f"~{_FROM} -1", source=_OUT)

    for c in (0, 1):
        code.copy(_TOPS[c], _AT, heap + 2 * c + 1)
        code.load(_AT, _BITS[c])
    code.load(_SEEN, _AT)
    code.add(_AT, _ROW)
    code.load(_AT, _STATE)

    for c in (0, 1):
        code.copy(_TOPS[c], _AT, heap + 2 * c)
        code.load(_AT, _POPPED)
        # The node above the top is free, so writing it is harmless if none is pushed.
        code.add(_AT, 4)
        code.store(_TOPS[c], _AT)
        code.add(_AT, 1)
        code.store(_BIT, _AT)
        code.copy(_TOPS[c], _PUSHED, 4)
        code.load(_NEW[c], _TOPS[c])
    return "\n".join(code.lines)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return compile_stacks(as_stacks(machine, start))


def _passes(program: str) -> tuple[str, _Machine]:
    """Run up to the first pass that prints ``_HALT``; return what each one printed."""
    io = ScriptedIO("")
    vm = _Machine(program, io)
    size = len(vm.program)
    for _ in range(2000):
        for _ in range(size):
            vm.step()
        if io.getvalue().endswith(_HALT):
            return io.getvalue(), vm
    raise AssertionError("still running")


def _printed(program: str) -> str:
    return _passes(program)[0].replace("\0", "").removesuffix(_HALT)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _printed, count=30)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _printed, count=20)


def test_a_machine_that_never_halts_never_prints_the_mark() -> None:
    check_endless("cheeseburger", compile_machine, steps=100_000, output=None)
    vm = _Machine(compile_machine(reporting(SPIN), (2, 0)), io := ScriptedIO(""))
    for _ in range(100 * len(vm.program)):
        vm.step()
    assert io.getvalue() == "\0" * 100


def test_a_pass_is_a_step_and_changes_nothing_after_the_halt() -> None:
    machine = as_stacks(reporting(DOUBLE), (3, 0))
    shown, vm = _passes(compile_stacks(machine))
    # Three pushes, 3 * 3 + 1 steps to double 3, and 1 + 1 + 2 * 6 + 1 to report 0, 6.
    assert len(shown) == 3 + 10 + 15 + 1
    before = dict(vm.memory)
    for _ in vm.program:
        vm.step()
    assert vm.memory == before


def test_exchanged_exits_give_another_answer() -> None:
    """The control: a compiler that takes a test's exits the wrong way round."""
    wrong: Machine = [
        (op, arg, *reversed(to)) if op == "dec" else (op, arg, *to)  # type: ignore[misc]
        for op, arg, *to in DOUBLE
    ]
    right = simulate(reporting(DOUBLE), (3, 0), 300)
    assert _printed(compile_machine(reporting(DOUBLE), (3, 0))) == right
    assert _printed(compile_machine(reporting(wrong), (3, 0))) != right
