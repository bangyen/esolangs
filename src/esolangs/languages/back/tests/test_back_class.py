"""Two-counter machines in Back: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.back.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.mirror_loops import Glyphs, draw

_TAPE = bit_tape.Tape(">", "<", "-", "-", "[", "]", str)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as a grid, which ends with a 1 left of the counters."""
    machine = machine[:-REPORTING]
    code = bit_tape.lower(machine, start, _TAPE)
    code += ">" * (len(machine) + 2) + "-*"
    return "\n".join(draw(code, Glyphs("+\\", 1, "+", "-")))


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    bits = native_runner(run)(code.splitlines()).replace(" ", "")
    bits = bits[bits.index("1") + 2 :]
    return "1" * bits[::2].count("1") + "0" + "1" * bits[1::2].count("1")


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Back", compile_machine)
