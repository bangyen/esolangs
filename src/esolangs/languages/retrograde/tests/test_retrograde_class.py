"""Two-counter machines in Retrograde: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.retrograde.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support import reversible_tape
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    short_cases,
)
from tests.support.two_stacks import check_stacks, has_stacks


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program; ``(`` and ``)`` are the page's loop."""
    code = reversible_tape.lower(machine[:-REPORTING], start)
    return code.replace("(", "*{{*").replace(")", "}{*}}")


def _final(machine: Machine, start: tuple[int, int]) -> str:
    """Return the counters on the last tape as the simulator prints them."""
    run = _Machine(compile_machine(machine, start), ScriptedIO())
    while not run.halted:
        run.step()
    ones = {cell for cell, bit in enumerate(run.memory) if bit}
    if has_stacks(machine):
        return " ".join(reversible_tape.stacks(machine[:-REPORTING], ones))
    first, second = reversible_tape.counters(machine[:-REPORTING], ones)
    return "1" * first + "0" + "1" * second


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    for machine, start, expected in short_cases(12, printing=False):
        assert _final(machine, start) == expected, (machine, start)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Retrograde", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        _final, str, count=8, long=6, final=lambda first, second: f"{first} {second}"
    )
