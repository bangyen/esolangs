"""Two-counter machines in LaserFuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.laserfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import REPORTING, Machine, check_compiler
from tests.support.mirror_loops import Glyphs, draw
from tests.support.two_stacks import as_stacks

_TAPE = bit_tape.Tape(">", "<", "+", "-", "[", "]", str)
#: Turns a beam that leaves ``o`` by any side to the right.
_START = [" }v", "}o}", " }^"]


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as a grid, which turns counter 1's cells into 2s."""
    machine = as_stacks(machine[:-REPORTING], start)
    code = bit_tape.lower(machine, (0, 0), _TAPE)
    code += ">" * (len(machine) + 7) + "[+>>]x"
    rows = ["", *draw(code, Glyphs("#/)", 1, "#"))]
    rows += [""] * (3 - len(rows))
    starts = [*_START, *[" " * 3] * (len(rows) - 3)]
    return "\n".join(a + b for a, b in zip(starts, rows, strict=True))


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    cells = native_runner(run)(code.splitlines()).split()
    # Each has two cells for 1.
    return "0".join("1" * (cells.count(cell) // 2) for cell in "12")


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)
