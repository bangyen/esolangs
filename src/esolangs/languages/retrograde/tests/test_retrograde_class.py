"""Machines with two stacks in Retrograde: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.retrograde.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support import reversible_tape
from tests.support.counter_machine import REPORTING, Machine, check_endless
from tests.support.two_stacks import as_stacks, check_stacks


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program; ``(`` and ``)`` are the page's loop."""
    code = reversible_tape.lower(as_stacks(machine[:-REPORTING], start))
    return code.replace("(", "*{{*").replace(")", "}{*}}")


def _final(machine: Machine, start: tuple[int, int]) -> str:
    """Return the stacks on the last tape."""
    run = _Machine(compile_machine(machine, start), ScriptedIO())
    while not run.halted:
        run.step()
    ones = {cell for cell, bit in enumerate(run.memory) if bit}
    return " ".join(reversible_tape.stacks(machine[:-REPORTING], ones))


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Retrograde", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        _final, str, count=8, long=6, final=lambda first, second: f"{first} {second}"
    )
