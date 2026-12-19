"""Two-counter machines in Bit~: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.bit_tilde.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import Tape, lower
from tests.support.counter_machine import Machine, check_compiler, check_endless


def _write(digit: int) -> str:
    """Print the eight cells from here as a byte, highest bit first."""
    flips = "".join("~>" if char == "1" else ">" for char in f"{48 + digit:08b}")
    back = "".join("<~" if char == "1" else "<" for char in f"{48 + digit:08b}"[::-1])
    return f"{flips}{'<' * 8}({'>' * 8}{back}"


_TAPE = Tape(">", "<", "~", "~", "{", "}", _write)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    return lower(machine, start, _TAPE)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Bit~", compile_machine)
