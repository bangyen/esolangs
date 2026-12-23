"""Two-counter machines in Thue: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.thue.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose state is ``[1^a (i) 1^b]``."""
    rules = []
    for state, (op, arg, *to) in enumerate(machine):
        go, *other = [f"({target})" for target in to]
        here = f"({state})"
        if op == "inc":
            rules.append(f"{here}::={'1' + go if arg == 0 else go + '1'}")
        elif op == "dec":
            one, end, empty = (
                (f"1{here}", f"[{here}", f"[{other[0]}")
                if arg == 0
                else (f"{here}1", f"{here}]", f"{other[0]}]")
            )
            rules += [f"{one}::={go}", f"{end}::={empty}"]
        elif op == "push":
            rules.append(f"{here}::={f'{to[1]}{go}' if arg == 0 else f'{go}{to[1]}'}")
        elif op == "pop":
            for symbol, then in zip("10", (go, other[0]), strict=True):
                one = f"{symbol}{here}" if arg == 0 else f"{here}{symbol}"
                rules.append(f"{one}::={then}")
            end, empty = (
                (f"[{here}", f"[{other[1]}")
                if arg == 0
                else (f"{here}]", f"{other[1]}]")
            )
            rules.append(f"{end}::={empty}")
        else:
            # The state waits until what prints has gone.
            rules += [f"{here}::=<{state}>{{{state}}}", f"<{state}>::=~{arg}"]
            rules += [f"{left}{{{state}}}::={left}{go}" for left in "01["]
    return "\n".join([*rules, "::=", f"[{'1' * start[0]}(0){'1' * start[1]}]"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Thue", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Thue")
    assert second == 2 * first
