"""Two-counter machines in Nandypants: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.nandypants.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.bit_tape import Tape, lower
from tests.support.counter_machine import Machine, check_compiler, check_endless


def _write(digit: int) -> str:
    """Append the digit's eight bits, lowest first."""
    return "".join("^\\^" if 48 + digit >> bit & 1 else "\\" for bit in range(8))


_TAPE = Tape("}", "{", "^", "^", "[", "]", _write)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, which keeps a 1 under tape b's pointer."""
    code = ["v"]
    loops: list[int] = []
    count = 0
    for char in lower(machine, start, _TAPE):
        if char == "[":
            # The odd number jumps forward on a 0, the even one back on a 1.
            loops.append(count)
            code.append(f" {2 * count + 1} {2 * count} ")
            count += 1
        elif char == "]":
            loop = loops.pop()
            code.append(f" {2 * loop} {2 * loop + 1} ")
        else:
            code.append(char)
    return "".join(code)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Nandypants", compile_machine)
