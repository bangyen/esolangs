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
