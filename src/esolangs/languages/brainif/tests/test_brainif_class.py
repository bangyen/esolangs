"""Two-counter machines in BrainIf: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.brainif.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_steps import lower
from tests.support.counter_machine import Machine, check_compiler, check_endless


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, on cells that hold 0 or 1 between steps."""
    steps = lower(machine, start)
    # A line is text, or a guard and the step to go to.
    lines: list[str | tuple[int, int]] = []
    begins = []

    def both(to: int) -> None:
        lines.extend([(0, to), (1, to)])

    for kind, arg, to in steps:
        begins.append(len(lines))
        if kind == "test":
            lines.extend([(1, arg), (0, to)])
            continue
        if kind == "move":
            # The guard after a move reads the new cell, so a 1 moves first and
            # then leaves.
            way = "right" if arg > 0 else "left"
            skip = len(lines) + 4
            lines.append(f"if 0 goto {skip + 1}")
            lines.append(f"if 1 move {way}")
            both(to)
            lines.append(f"if 0 move {way}")
        elif kind == "write":
            # A 1 becomes 0 by wrapping.
            values = range(1) if arg else range(1, 256)
            lines.extend(f"if {value} increment" for value in values)
        else:
            lines.extend(f"if {value} increment" for value in range(48 + arg))
            lines.append(f"if {48 + arg} output")
            lines.extend(f"if {value} increment" for value in range(48 + arg, 256))
        both(to)
    begins.append(len(lines))
    return "\n".join(
        line if isinstance(line, str) else f"if {line[0]} goto {begins[line[1]] + 1}"
        for line in [*lines, "if 2 output"]
    )


def _run(code: str) -> str:
    return native_runner(run)(code.splitlines())


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("BrainIf", compile_machine)
