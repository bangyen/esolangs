"""Two-counter machines, by arithmetic alone: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from math import isqrt

from esolangs.languages.blindfolded_arithmetic.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: ``i`` is 1, and ``e`` is the state."""
    machine = machine[:-REPORTING]
    # The program is run over and over, so the first pass sets up, in a
    # state of its own.
    halt, code = len(machine), []

    def here(state: int) -> None:
        """Set ``c`` to whether this is the state."""
        code.append("d = i - i")
        code.extend(["d = d + i"] * state)
        code.extend(["c = e - d", "c = c * c", "c = c + i", "c = i / c"])

    def move(old: int, new: int, when: str) -> None:
        """Add ``new - old`` to the state where ``when`` is 1."""
        code.extend([f"e = e {'+' if new > old else '-'} {when}"] * abs(new - old))

    here(0)
    for counter, value in zip("ab", start, strict=True):
        code += [f"{counter} = {counter} + c"] * value
    move(0, 1, "c")
    for state, (op, arg, *to) in enumerate(machine, 1):
        counter = "ab"[arg]
        here(state)
        if op == "inc":
            code.append(f"{counter} = {counter} + c")
        else:
            # ``d`` is whether this is the state and the counter is 0.
            code += [f"d = {counter} + i", "d = i / d", "d = d * c"]
            code += [f"{counter} = {counter} - c", f"{counter} = {counter} + d"]
            move(to[0], to[1], "d")
        move(state, to[0] + 1, "c")
    # Print 1 + (a + b)^2 + a, by dividing by 0.
    here(halt + 1)
    code += ["d = a + b", "d = d * d", "d = d + a", "d = d * c"]
    code += ["c = i - c", "i = i + d", "d = d / c"]
    return "\n".join(code)


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    value = int(native_runner(run)(code, "1")) - 1
    both = isqrt(value)
    first = value - both * both
    return "1" * first + "0" + "1" * (both - first)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Blindfolded Arithmetic", compile_machine, stdin="1")
