"""Two-counter machines in 1 + i: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import pytest

from esolangs.languages.one_i.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)

#: -1 and 1, and the number below 0 as a sum.
_MINUS = "ii*"
_PLUS = "ii*:*"


def _number(value: int) -> str:
    unit = _PLUS if value > 0 else _MINUS
    return unit + (unit + "+") * (abs(value) - 1) if value else f"{_PLUS}{_MINUS}+"


def _choose(nonzero: str, zero: str) -> str:
    """Pop a number and run one of the two."""
    # ``)`` and ``(`` hold it at the bottom; both functions stay for the one run.
    return f")[$$ {zero}][$$ {nonzero}](?"


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, one function that calls itself for each step.

    From the bottom the stack is that function, the counters and the state.
    """

    def add(value: int) -> str:
        return _number(value) + "+" if value else ""

    body = [")$"]
    for state, (op, arg, *to) in enumerate(machine):
        # Roll the counter to the top, and back.
        away, back = (")" * (2 - arg), "(" * (2 - arg)) if op != "out" else ("", "")
        go, *other = [back + add(target - state) for target in to]
        if op == "out":
            code = f"{_number(arg)}p{go}"
        elif op == "inc":
            code = f"{away}{_PLUS}+{go}"
        else:
            code = f"{away}:{_choose(f'{_MINUS}+{go}', other[0])}"
        body.append(f":{add(-state)}{_choose('', code)}")
    # Put the function over one that drops it, then call it unless all is done.
    body.append(f":{add(-len(machine))})[$$](%(?")
    function = f"[{''.join(body)}]"
    return f"{_number(start[0])}{_number(start[1])}{_number(0)}[]{function}i?"


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("1 + i", compile_machine)
