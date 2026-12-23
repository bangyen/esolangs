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
from tests.support.two_stacks import check_stacks, number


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
        elif op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            code += [f"d = {counter} + i", *["d = d + i"] * to[1]]
            code += ["d = d * c", f"{counter} = {counter} + d"]
        elif op == "pop":
            code += [f"d = {counter} + i", "d = i / d", "d = d * c"]
            code += [f"{counter} = {counter} - c", f"{counter} = {counter} + d"]
            move(to[1], to[2], "d")
            move(state, to[1] + 1, "c")
            # ``d`` is the half, if this is the state, and ``c`` then the bit.
            code += ["d = i + i", f"d = {counter} / d", "d = d * c"]
            code += [f"{counter} = {counter} - d"] * 2
            code += [f"c = c * {counter}", f"{counter} = {counter} - c"]
            code.append(f"{counter} = {counter} + d")
            move(to[1], to[0], "c")
            continue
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


def _shown(first: int, second: int) -> int:
    """Return what the halting state prints."""
    return 1 + (first + second) ** 2 + first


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


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine,
        lambda code: native_runner(run)(code, "1"),
        final=lambda first, second: str(_shown(number(first), number(second))),
    )


def compile_number(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with one number, ``a = 2^x 3^y``; ``e`` is the state.

    ``b``, ``c`` and ``d`` are set before they are read in each state's lines, so
    no value but ``a`` and the bounded ``e`` lasts from one pass to the next.
    """
    machine = machine[:-REPORTING]
    halt, code = len(machine), []

    def here(state: int) -> None:
        code.append("d = i - i")
        code.extend(["d = d + i"] * state)
        code.extend(["c = e - d", "c = c * c", "c = c + i", "c = i / c"])

    def move(old: int, new: int, when: str) -> None:
        code.extend([f"e = e {'+' if new > old else '-'} {when}"] * abs(new - old))

    def times(prime: int) -> None:
        """Multiply ``a`` by ``prime`` where ``c`` is 1."""
        code.append("d = a * c")
        code.extend(["a = a + d"] * (prime - 1))

    here(0)
    code.append("a = a + c")
    for prime, value in zip((2, 3), start, strict=True):
        for _ in range(value):
            times(prime)
    move(0, 1, "c")
    for state, (op, arg, *to) in enumerate(machine, 1):
        prime = 2 + arg
        here(state)
        if op == "inc":
            times(prime)
            move(state, to[0] + 1, "c")
            continue
        # ``d`` is 1 if ``prime`` divides ``a`` and this is the state.
        code += ["b = i + i", *["b = b + i"] * (prime - 2)]
        code += ["d = a / b", "d = d * b", "d = a - d", "d = d * d", "d = d + i"]
        code += ["d = i / d", "d = d * c", "b = a / b", "b = b * d"]
        code += ["a = a - b"] * (prime - 1)
        move(to[1], to[0], "d")
        move(state, to[1] + 1, "c")
    # Print 1 + a, by dividing by 0.
    here(halt + 1)
    code += ["d = a * c", "c = i - c", "i = i + d", "d = d / c"]
    return "\n".join(code)


def _run_number(code: str) -> str:
    """Return the counters from the printed ``1 + 2^x 3^y``."""
    value = int(native_runner(run)(code, "1")) - 1
    counts = []
    for prime in (2, 3):
        count = 0
        while value % prime == 0:
            value //= prime
            count += 1
        counts.append(count)
    assert value == 1
    return "1" * counts[0] + "0" + "1" * counts[1]


def test_one_number_is_enough() -> None:
    check_compiler(compile_number, _run_number)
