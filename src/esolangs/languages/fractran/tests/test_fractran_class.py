"""Two-counter machines in FRACTRAN: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.fractran.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)


def _primes(count: int) -> list[int]:
    found: list[int] = []
    number = 2
    while len(found) < count:
        if all(number % prime for prime in found):
            found.append(number)
        number += 1
    return found


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: the counters are the exponents of 2 and 3."""
    machine = machine[:-REPORTING]
    halt = len(machine)
    two, three, *rest = _primes(2 * halt + 4)
    # A state has a prime to run from and one to arrive by, so that it can
    # come back to itself.
    run_by, arrive = rest[::2], rest[1::2]
    counters = (two, three)
    fractions = [f"{run_by[i]}/{arrive[i]}" for i in range(halt)]
    fractions.append(f"1/{arrive[halt]}")
    for state, (op, arg, *to) in enumerate(machine):
        here, counter = run_by[state], counters[arg]
        if op == "inc":
            fractions.append(f"{arrive[to[0]]}*{counter}/{here}")
        else:
            fractions.append(f"{arrive[to[0]]}/{here}*{counter}")
            fractions.append(f"{arrive[to[1]]}/{here}")
    value = f"{two}^{start[0]}*{three}^{start[1]}*{arrive[0]}"
    return " ".join([value, *fractions])


def _run(code: str) -> str:
    """Return the counters as the simulator prints them."""
    value = int(native_runner(run)(code))
    twos = threes = 0
    while value % 2 == 0:
        value, twos = value // 2, twos + 1
    while value % 3 == 0:
        value, threes = value // 3, threes + 1
    assert value == 1
    return "1" * twos + "0" + "1" * threes


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("FRACTRAN", compile_machine)
