"""Two-counter machines in Unsquare: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.unsquare.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    check_two_numbers,
)

#: Put the two values under the top one the other way round.
_UNDER = "ASP"


def _push(value: int) -> str:
    return "OA" + "+" * value + "P"


def _state(op: str, arg: int, *to: int) -> str:
    """Return a state's code, which pushes the next one's number."""
    go, *other = map(_push, to)
    if op == "out":
        return "IA" + "+" * 24 + ("OA" + "+" * 24 if not arg else "") + "PoA" + go
    swap, back = ("", "") if arg else ("S", _UNDER)
    if op == "inc":
        return f"{swap}A+P{go}{back}"
    # Only a 0 skips the first loop, which leaves 1: they become -2 and 0.
    return f"{swap}A>-P{go}IA<x->O{other[0]}OA<{back}"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, with the counters on the stack.

    Numbers are doubled, as a loop stops at 1.  A state is told by how many
    loops its number gets into, less 1 each; the halting state is 0.
    """
    count = len(machine)
    code = ""
    for state in reversed(range(count)):
        op, arg, *to = machine[state]
        targets = [0 if target == count else target + 1 for target in to]
        code = f">{code}IA<x->{_state(op, arg, *targets)}OA<"
        code = f"-{code}"
    return f"{_push(start[0])}{_push(start[1])}OA+>{code}A<"


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Unsquare", compile_machine)


class _Values(_Machine):
    @property
    def memory(self) -> list[int]:
        """The accumulator and the stack."""
        return [self.acc, *self.stack]


def _load(code: str) -> _Values:
    return _Values(code, ScriptedIO(""))


@pytest.mark.medium
def test_two_numbers_grow_and_no_other() -> None:
    check_two_numbers(compile_machine, _load)
