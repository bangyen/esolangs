"""Two-counter machines in Fargo: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.fargo.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return one recursive function; state ``i`` and counter ``v`` are 2^i and 2^v."""
    arms = []
    for state, (op, arg, *to) in enumerate(machine):
        here, after, *other = (f"{1 << i:b}" for i in (state, *to))
        counter = "ab"[arg]
        grown, less = (
            " ".join(f"{act} {name}" if name == counter else name for name in "ab")
            for act in "><"
        )
        if op == "inc":
            body = f"step {after} {grown}"
        elif op == "dec":
            body = (
                f"| : < {counter} step {after} {less}"
                f" : & {counter} 1 step {other[0]} a b"
            )
        elif op == "push":
            # A stack is 1, and then two bits more for each on it: the bit, and a 0.
            grown = " ".join(
                f"| {to[1]}0 > > {name}" if name == counter else name for name in "ab"
            )
            body = f"step {after} {grown}"
        elif op == "pop":
            less = " ".join(f"< < {name}" if name == counter else name for name in "ab")
            here_, nought, empty = (f"{1 << i:b}" for i in to)
            body = (
                f"| : ^ 1 & {counter} 1 | : & {counter} 10 step {here_} {less}"
                f" : ^ 10 & {counter} 10 step {nought} {less}"
                f" : & {counter} 1 step {empty} a b"
            )
        else:
            body = f"| % 0 {arg} | $ step {after} a b"
        arms.append(f": & s {here} {body}")
    code = "".join(f"| {arm} " for arm in arms[:-1]) + arms[-1]
    a, b = (f"{1 << value:b}" for value in start)
    return f"step s a b {code}\nstep 1 {a} {b}"


@pytest.mark.slow
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run))


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Fargo", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, native_runner(run), count=20)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Fargo")
    assert second == 2 * first
