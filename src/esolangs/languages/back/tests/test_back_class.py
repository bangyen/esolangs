"""Two-counter machines in Back: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.back.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import REPORTING, Machine, check_compiler
from tests.support.mirror_loops import Glyphs, draw
from tests.support.two_stacks import as_stacks

_TAPE = bit_tape.Tape(">", "<", "-", "-", "[", "]", str)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as a grid, which ends with a 1 left of the counters."""
    machine = as_stacks(machine[:-REPORTING], start)
    code = bit_tape.lower(machine, (0, 0), _TAPE)
    code += ">" * (len(machine) + 2) + "-*"
    return "\n".join(draw(code, Glyphs("+\\", 1, "+", "-")))


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    tape = native_runner(run)(code.splitlines()).splitlines()[0]
    bits = "".join(c for c in tape if c in "01")
    bits = bits[bits.index("1") + 2 :]
    # Each is twice a 1 for 1.
    return "0".join("1" * (bits[at::2].count("1") // 2) for at in (0, 1))


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)
