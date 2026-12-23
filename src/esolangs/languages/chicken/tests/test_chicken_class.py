"""Two-counter machines in Chicken: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.chicken.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps, has_stacks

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


def compile_queue(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with both counters in the digits of one number ``n``.

    It is a queue: a 4, then a 1 for each of counter 0, a 2 for each of counter 1
    and 3s, in any order.  An operation starts and ends with the 4 in front.
    """
    machine = machine[:-REPORTING]
    #: Opcodes, names of places, and names of the places that a jump goes to.
    code: list[int | str | tuple[str]] = []

    def push(value: int) -> int:
        return value + 10

    # Cell 2 holds the number, over which the first two cells jump.
    number: list[int | str | tuple[str]] = [push(2), 6, 0]
    # The source of this load is cell 2, a string, so 0 is its first digit.
    front: list[int | str | tuple[str]] = [push(0), 6, 2]

    def turn(digit: list[int | str | tuple[str]]) -> None:
        """Move the front digit ``d`` to the back as ``digit``."""
        # ``n + digit`` is a string, ``1 + n - n`` is ``10^length``, and cell 1
        # is the empty input, which makes the difference a string again.
        code.extend([push(1), 6, 0, *number, *digit, 2, *front])
        code.extend([push(1), *number, 2, *number, 3, 4, 3, 2, push(2), 7])

    def jump(place: str, digit: int | None = None) -> None:
        """Go to ``place``, if the front digit is ``digit``."""
        test = [push(1)] if digit is None else [*front, push(digit), 5]
        code.extend([*test, (place,)])

    # Cell 2 starts as an opcode that pushes; make it the number.
    code += [push(1), 6, 0, push(4), 2]
    for digit, count in enumerate(start, 1):
        code += [push(digit), 2] * count
    code += [push(2), 7]
    for state, (op, arg, *to) in enumerate(machine):
        code.append(f"{state}")
        if op == "inc":
            code += [*number, push(1 + arg), 2, push(2), 7]
            jump(f"{to[0]}")
            continue
        turn(front)
        code.append(f"{state} look")
        jump(f"{state} found", 1 + arg)
        jump(f"{to[1]}", 4)
        turn(front)
        jump(f"{state} look")
        code.append(f"{state} found")
        turn([push(3)])
        code.append(f"{state} back")
        jump(f"{to[0]}", 4)
        turn(front)
        jump(f"{state} back")
    code += [f"{len(machine)}", *number, 0]

    # A jump takes four cells, and cells 0 to 2 are not the program's.
    places, at = {}, 3
    for item in code:
        if isinstance(item, str):
            places[item] = at
        at += 4 if isinstance(item, tuple) else not isinstance(item, str)
    cells = [push(0)]
    for item in code:
        if isinstance(item, tuple):
            offset = places[item[0]] - (len(cells) + 2 + 4)
            cells += [push(max(offset, 0)), push(max(-offset, 0)), 3, 8]
        elif isinstance(item, int):
            cells.append(item)
    return "\n".join(" ".join(["chicken"] * count) for count in cells) + "\n"


def _run_queue(code: str) -> str:
    """Return the counters, having checked that only cell 2 grows."""
    machine = _Machine(code, ScriptedIO(""))
    size = len(machine.stack)
    while not machine.halted:
        machine.step()
        assert len(machine.stack) <= size + 8
    shown = native_runner(run)(code)
    return "1" * shown.count("1") + "0" + "1" * shown.count("2")


def test_one_number_is_enough() -> None:
    check_compiler(compile_queue, _run_queue)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Chicken")
    assert second == 2 * first
