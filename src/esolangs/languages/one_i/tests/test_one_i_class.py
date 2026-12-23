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
from tests.support.two_stacks import check_stacks, extra_steps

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
        go, *other = [
            back + add(target - state) for target in (to[:1] if op == "push" else to)
        ]
        if op == "out":
            code = f"{_number(arg)}p{go}"
        elif op == "inc":
            code = f"{away}{_PLUS}+{go}"
        elif op == "push":
            # A bit ``b`` on a stack ``n`` makes it ``2 n + 1 + b``.
            code = f"{away}{_number(2)}*{_number(1 + to[1])}+{go}"
        elif op == "pop":
            half = f"{_number(2)}/*"
            # ``(-1)^n`` tells the bit.
            bit = _choose(f"{_number(-2)}+{half}{go}", f"{_MINUS}+{half}{other[0]}")
            code = f"{away}:{_choose(f':){_MINUS}(^{_PLUS}+{bit}', other[1])}"
        else:
            code = f"{away}:{_choose(f'{_MINUS}+{go}', other[0])}"
        body.append(f":{add(-state)}{_choose('', code)}")
    counters = f"{_number(start[0])}{_number(start[1])}"
    return _calling_itself(counters, body, len(machine))


def _calling_itself(counters: str, body: list[str], halt: int) -> str:
    # Put the function over one that drops it, then call it unless all is done.
    again = f":{_number(-halt)}+)[$$](%(?"
    return f"{counters}{_number(0)}[][{''.join(body)}{again}]i?"


def compile_complex(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program with the counters as one number, ``a + bi``.

    From the bottom the stack is the function, that number and the state.
    """
    body = [")$"]
    for state, (op, arg, *to) in enumerate(machine):
        go, *other = [f"{_number(target - state)}+" for target in to]
        unit, less = ("i", "ii*i*") if arg else (_PLUS, _MINUS)
        if op == "out":
            code = f"{_number(arg)}p{go}"
        elif op == "inc":
            code = f"){unit}+({go}"
        else:
            # ``n`` and its conjugate add to 2a, and differ by 2bi.
            part = f"::c{_MINUS}*+" if arg else "::c+"
            code = f"){part}{_choose(f'{less}+({go}', f'({other[0]}')}"
        body.append(f":{_number(-state)}+{_choose('', code)}")
    number = f"{_number(start[0])}{_number(start[1])}i*+"
    return _calling_itself(number, body, len(machine))


_run = native_runner(run)


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("1 + i", compile_machine)


@pytest.mark.medium
def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run, count=20)


@pytest.mark.medium
def test_one_complex_number_is_enough() -> None:
    check_compiler(compile_complex, _run)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "1 + i")
    assert second == 2 * first
