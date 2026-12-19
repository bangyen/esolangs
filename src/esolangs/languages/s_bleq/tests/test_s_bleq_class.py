"""Two-counter machines in S*bleq: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.s_bleq.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: each state takes nine cells, and the data follow."""
    size = 9 * len(machine)
    # The counters, 0, 1, -1, the two digits, and cells holding jump targets.
    first, zero, one, less, digits = size, size + 2, size + 3, size + 4, size + 5
    data = [*start, 0, 1, -1, 48, 49]

    def target(address: int) -> int:
        """Return a cell that holds ``address``."""
        data.append(address)
        return size + len(data) - 1

    def state_cell(state: int) -> int:
        return target(-1 if state == len(machine) else 9 * state)

    cells: list[int] = []
    for state, (op, arg, *to) in enumerate(machine):
        here = 9 * state
        if op == "out":
            code = [-3, digits + arg, zero]
        elif op == "inc":
            code = [first + arg, less, target(here + 3)]
        else:
            # Taking 0 off a counter jumps if it is 0.
            code = [first + arg, zero, state_cell(to[1])]
            code += [first + arg, one, target(here + 6)]
        code += [zero, zero, state_cell(to[0])]
        cells += code + [0] * (9 - len(code))
    return " ".join(map(str, [*cells, *data]))


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("S*bleq", compile_machine)
