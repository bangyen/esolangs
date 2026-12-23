"""Two-counter machines in Trml: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.trml.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks, extra_steps

#: The first state's character.
_FIRST = 0x4E00


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose text is ``[1^a q 1^b]`` in state q."""
    rules = []
    machine = machine[:-REPORTING]
    for state, (op, arg, *to) in enumerate(machine):
        here = chr(_FIRST + state)
        go, *other = [chr(_FIRST + target) for target in to]
        if op == "inc":
            rules.append(f"{here}:{'1' + go if arg == 0 else go + '1'}")
        elif op == "push":
            rules.append(f"{here}:{f'{to[1]}{go}' if arg == 0 else f'{go}{to[1]}'}")
        elif op == "pop" and arg == 0:
            rules += [f"1{here}:{go}", f"0{here}:{other[0]}", f"[{here}:[{other[1]}"]
        elif op == "pop":
            rules += [f"{here}1:{go}", f"{here}0:{other[0]}", f"{here}]:{other[1]}]"]
        elif arg == 0:
            rules += [f"1{here}:{go}", f"[{here}:[{other[0]}"]
        else:
            rules += [f"{here}1:{go}", f"{here}]:{other[0]}]"]
    rules.append(f"{chr(_FIRST + len(machine))}:0")
    text = f"[{'1' * start[0]}{chr(_FIRST)}{'1' * start[1]}]"
    return "".join(f"{rule};" for rule in rules) + "$" + text


def _run(code: str) -> str:
    return native_runner(run)(code).strip("[]")


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Trml", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        compile_machine, _run, final=lambda first, second: f"{first}0{second[::-1]}"
    )


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Trml", final=True)
    assert second == 2 * first
