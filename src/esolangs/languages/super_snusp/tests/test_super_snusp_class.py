"""Two-counter machines in Super SNUSP: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.super_snusp.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support import bit_tape
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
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


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Super SNUSP", compile_machine)
