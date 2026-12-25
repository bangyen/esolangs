"""Two-counter machines in Super SNUSP: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from math import lcm

import pytest

from esolangs.languages.super_snusp.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    prime_counters,
    prime_rules,
)
from tests.support.mirror_loops import Glyphs, draw
from tests.support.two_stacks import check_stacks, extra_steps

_TAPE = bit_tape.Tape(">", "<", ")", "(", "[", "]", lambda digit: f"{48 + digit}.0")


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as a grid."""
    code = bit_tape.lower(machine, start, _TAPE)
    return "\n".join(draw('"' + code, Glyphs("?\\", 1, "!")))


def _run(code: str) -> str:
    return native_runner(run)(code.splitlines())


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=60)


def compile_cell(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program on one cell, with at most two values stacked.

    The first of them is ``base``, which every divisor divides, so ``n / q`` is
    ``n (base / q) / base``.  The top row is a loop, which row 2 leads back.
    """
    rules, halt, first = prime_rules(machine, start)
    power = 2 ** max(max(rule) for rule in [*rules, (halt, 0)]).bit_length()
    base = lcm(power, halt, *(old for old, _ in rules))
    head = f'"{base}{{ {first}!'
    top, low = head + "/", " " * len(head) + " "
    for old, new in [*rules, (halt, 0)]:
        # ``m = floor(power n / old)`` is 0 mod ``power`` iff ``old`` divides
        # ``n``.  It is stacked, and the residue is in the cell.
        top += f"{{{power * (base // old)}*$:{{{power - 1}&?"
        low = low.ljust(len(top))
        yes, no = (f"{new}*" if new else "}#'"), f"{old}*"
        width = max(len(yes), len(no)) + 1
        top += "\\" + yes.ljust(width) + "!/"
        low += "\\" + no.ljust(width + 1) + "/"
        # Over ``power``, rounded up, as the floor took off less than 1 in all.
        top += f"${{{power - 1}+${{{base // power}*$:"
    end = len(top)
    back = " " * len(head) + "\\" + " " * (end - len(head) - 1) + "/"
    return "\n".join([top + "\\", low.ljust(end + 1), back])


def _run_cell(code: str) -> str:
    """Return the counters, having checked the cells and the stack on the way."""
    assert not set(code) & set("<>")
    machine = _Machine(code.splitlines(), ScriptedIO(""))
    tallest = 0
    while not machine.halted:
        machine.step()
        tallest = max(tallest, len(machine.stack))
    assert tallest == 2
    return prime_counters(int(_run(code)))


def test_one_cell_and_two_stacked_values_are_enough() -> None:
    check_compiler(compile_cell, _run_cell)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Super SNUSP", compile_cell)


def compile_stacks(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with a stack in each of two cells.

    A bit ``b`` on top of ``n`` is ``2 n + 1 + b``.  A loop on ``run`` tries the states'
    flags in turn, so no cell is further away on a higher stack.
    """
    assert start == (0, 0)
    run_flag, test, other, bit, zero, flags = range(2, 8)
    code = ['"']
    at = 0

    def on(cell: int, text: str) -> None:
        nonlocal at
        code.append((">" if cell > at else "<") * abs(cell - at) + text)
        at = cell

    def times(cell: int, command: str, value: int) -> None:
        """Apply a command with a constant to a cell."""
        on(other, f"{value}{{0")
        on(cell, f"{command}$")

    def enter(state: int) -> None:
        """Set a state's flag, in as many steps as any other's."""
        on(flags + state, "1")
        on(run_flag, " " * 2 * (3 * len(machine) - state))

    def branch(cell: int, flag: int, some: int) -> None:
        """Take ``cell`` to 0 and set ``some`` if it was not, or leave ``flag`` at 1."""
        on(flag, "1")
        on(cell, "[0")
        on(flag, "0")
        enter(some)
        on(cell, "]")

    halt = len(machine)
    # A pop is two states: the second, past the halt, has found an item.
    found: list[tuple[int, int, int]] = []
    enter(0)
    on(run_flag, "1[")
    for state, (op, arg, *to) in enumerate(machine):
        on(flags + state, "[0")
        if op == "out":
            on(other, f"{48 + arg}.0")
            enter(to[0])
        elif op == "push":
            times(arg, "*", 2)
            on(arg, ")" * (1 + to[1]))
            enter(to[0])
        else:
            on(arg, "{")
            on(test, "}$")
            branch(test, zero, halt + 1 + len(found))
            on(zero, "[0")
            enter(to[2])
            on(zero, "]")
            found.append((arg, to[0], to[1]))
        on(flags + state, "]")
    for nth, (arg, one, none) in enumerate(found):
        on(flags + halt + 1 + nth, "[0")
        on(arg, "({")
        on(bit, "}$")
        times(bit, "&", 1)
        times(arg, ":", 2)
        branch(bit, zero, one)
        on(zero, "[0")
        enter(none)
        on(zero, "]")
        on(flags + halt + 1 + nth, "]")
    on(flags + halt, "[0")
    on(run_flag, "0")
    on(flags + halt, "]")
    on(run_flag, "]")
    return "\n".join(draw("".join(code), Glyphs("?\\", 1, "!")))


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _run, count=20)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "Super SNUSP")
    assert second == 2 * first
