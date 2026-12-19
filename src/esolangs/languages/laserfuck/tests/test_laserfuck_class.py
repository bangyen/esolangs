"""Two-counter machines in LaserFuck: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.laserfuck.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.mirror_loops import Glyphs, draw

_TAPE = bit_tape.Tape(">", "<", "+", "-", "[", "]", str)
#: Turns a beam that leaves ``o`` by any side to the right.
_START = [" }v", "}o}", " }^"]


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as a grid, which turns counter 1's cells into 2s."""
    machine = machine[:-REPORTING]
    code = bit_tape.lower(machine, start, _TAPE)
    code += ">" * (len(machine) + 5) + "[+>>]x"
    rows = ["", *draw(code, Glyphs("#/)", 1, "#"))]
    rows += [""] * (3 - len(rows))
    starts = [*_START, *[" " * 3] * (len(rows) - 3)]
    return "\n".join(a + b for a, b in zip(starts, rows, strict=True))


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    cells = native_runner(run)(code.splitlines()).split()
    return "1" * cells.count("1") + "0" + "1" * cells.count("2")


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("LaserFuck", compile_machine)
