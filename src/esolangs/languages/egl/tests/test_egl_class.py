"""Two-counter machines in EGL: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.egl.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return a one-row grid: a flag a state, then run, a, b, spare, test, 1 and 0."""
    size = len(machine)
    halt, spare, test, one, zero = size, size + 3, size + 4, size + 5, size + 6
    running = size + 7
    out, at = [f"{size + 8},1:"], 0

    def go(cell: int, text: str) -> None:
        nonlocal at
        out.append((">" if cell > at else "<") * abs(cell - at) + text)
        at = cell

    go(0, "+")
    for counter, value in enumerate(start):
        go(size + 1 + counter, "+" * value)
    go(one, "+")
    go(running, "+(")
    for state, (op, arg, *to) in enumerate(machine):
        go(state, "(-")
        if op == "out":
            go(one if arg else zero, "=")
            go(to[0], "+")
        elif op == "inc":
            go(size + 1 + arg, "+")
            go(to[0], "+")
        else:
            counter = size + 1 + arg
            go(test, "+")
            go(to[1], "+")
            go(counter, "(-")
            go(spare, "+")
            go(counter, ")")
            go(spare, "(-")  # moves the counter back, less one the first time
            go(counter, "+")
            go(test, "(-")
            go(counter, "-")
            go(to[0], "+")
            go(to[1], "-")
            go(test, ")")
            go(spare, ")")
            go(test, "(-)")
        go(state, ")")
    go(halt, "(-")
    go(running, "-")
    go(halt, ")")
    go(running, ")")
    return "".join(out)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run))


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("EGL", compile_machine)
