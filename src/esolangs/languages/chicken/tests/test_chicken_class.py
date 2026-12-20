"""Two-counter machines in Chicken: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.chicken.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, has_stacks

#: How many cells a state takes, with counters and with stacks.
_SIZES = 21, 36


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with the counters and the output in cells after it.

    A stack is every other cell after those, from a 0 up, with a 1 for a 1 and a 2 for
    a 0.  Its counter is then the place of its top.
    """
    stacks = has_stacks(machine)
    size = _SIZES[stacks]
    # Cells 0 and 1 are not the program's.
    end = size * len(machine) + 2
    first, shown = end + 4, end + 6

    def push(value: int) -> int:
        return value + 10

    def load(cell: int) -> list[int]:
        return [push(cell), 6, 0]

    def jump(here: int, state: int) -> list[int]:
        """Return four cells from ``here`` that jump if the top is true."""
        offset = size * state + 2 - (here + 4)
        return [push(max(offset, 0)), push(max(-offset, 0)), 3, 8]

    cells: list[int] = []
    for op, arg, *to in machine:
        here = len(cells) + 2
        code = load(shown if op == "out" else first + arg)
        if op == "out":
            code += [push(48 + arg), 9, 2, push(shown), 7]
        elif op == "push":
            code += [push(2), 2, push(first + arg), 7]
            code += [push(2 - to[1]), *load(first + arg), 7]
        elif op == "pop":
            code += [6, 0, push(0), 5, *jump(here + 7, to[2])]
            code += [*load(first + arg), push(2), 3, push(first + arg), 7]
            code += [*load(first + arg), push(2), 2, 6, 0, push(1), 5]
            code += jump(here + len(code), to[0])
            to.pop(0)
        elif op == "inc":
            code += [push(1), 2, push(first + arg), 7]
        else:
            code += [push(0), 5, *jump(here + 5, to[1]), *load(first + arg)]
            code += [push(1), 3, push(first + arg), 7]
        code += [push(1), *jump(here + len(code) + 1, to[0])]
        cells += code + [0] * (size - len(code))
    # A last cell that is not empty, as empty lines at the end are dropped.
    data = [end + 7, end + 8, 0, 0, 0] if stacks else [*start, 0]
    cells += [*load(shown), 0, *data, 1]
    return "\n".join(" ".join(["chicken"] * count) for count in cells)


def _run(code: str) -> str:
    """Return the digits, printed after a 0 as ``&#48;`` and ``&#49;``."""
    shown = native_runner(run)(code).removeprefix("0")
    return shown.replace("&#48;", "0").replace("&#49;", "1")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Chicken", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)
