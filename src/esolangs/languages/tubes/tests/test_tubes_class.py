"""Two-counter machines in Tubes: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.tubes.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)

#: ``<`` turns back along the middle row, so that the double line moves left.
_LEFT = ["──┐┌", "┌═┘│", "└──┘"]
_PARTS = {">": ["═"], "<": _LEFT, "+": ["◉"], ".": ["◆"]}


def _beside(blocks: list[list[str]]) -> list[str]:
    height = max(map(len, blocks), default=1)
    rows = [""] * height
    for block in blocks:
        for nth in range(height):
            rows[nth] += block[nth] if nth < len(block) else " " * len(block[0])
    return rows


def _loop(body: list[str]) -> list[str]:
    """Return a loop: a 0 stays on the top row, and a 1 goes round below it.

    A way in that has two ways on takes the first on a 0.  So the 1 becomes a 0
    where the way back joins, and a 1 again after.
    """
    width, height = len(body[0]), len(body)
    rows = ["┬" + "─" * (width + 2) + "┬"]
    rows += ["◉" + " " * (width + 2) + "│"] * 3
    body = body + [" " * width] * (4 - height)
    # The test at the end, then three steps down to a 0.
    ends = ["┬┘", "◉ ", "◉ ", "◉ ", *["│ "] * (len(body) - 4)]
    for nth, (row, after) in enumerate(zip(body, ends, strict=True)):
        rows.append(("│ " if nth else "├◉") + row + after)
    return [*rows, "└" + "─" * (width + 1) + "┘ "]


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program as a grid."""
    tape = bit_tape.Tape(
        ">", "<", "+", "+++", "[", "]", lambda d: "+" * d + "." + "+" * (-d % 4)
    )
    stack: list[list[list[str]]] = [[]]
    for char in bit_tape.lower(machine, start, tape):
        if char == "[":
            stack.append([])
        elif char == "]":
            body = _beside(stack.pop())
            stack[-1].append(_loop(body))
        else:
            stack[-1].append(_PARTS[char])
    return "\n".join(_beside([["▶"], *stack[0], ["▷"]]))


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run, count=100)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Tubes", compile_machine)
