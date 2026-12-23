"""Two-counter machines in S*bleq: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from esolangs.languages.s_bleq.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import run_program
from tests.support import subtract_machine
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    check_two_numbers,
)
from tests.support.two_stacks import check_stacks, extra_steps

#: The cells after the program: the counters, 0, 1, -1, a spare 0 and 1, the digits.
_ZERO, _ONE, _LESS, _SPARE, _UNIT, _DIGITS = 2, 3, 4, 5, 6, 7
_DATA = [0, 1, -1, 0, 1, 48, 49]
#: An instruction's two operands as data cells, and the state it jumps to if any.
type _Code = list[tuple[int, int, int | None]]


def _keep_first(op: str, arg: int, to: list[int]) -> _Code:
    if op == "inc":
        return [(arg, _LESS, None)]
    # Taking 0 off a counter jumps if it is 0.
    return [(arg, _ZERO, to[1]), (arg, _ONE, None)]


def _keep_second(op: str, arg: int, to: list[int]) -> _Code:
    """A counter ``c`` becomes ``1 - c`` or ``-c``, so two of these change it by 1."""
    if op == "inc":
        return [(_ZERO, arg, None), (_ONE, arg, None)]
    # ``1 - c`` is 1 only for 0.  The last of three 1s is a 0 again, which jumps.
    return [(_ONE, arg, -1), (_ONE, arg, to[1]), (_ZERO, arg, None)]


def _keep_both(op: str, arg: int, to: list[int]) -> _Code:
    """What is taken off is lost, so 1 and -1 are made again from a spare."""
    clear = (_SPARE, _SPARE, None)
    if op == "inc":
        minus = (_SPARE, _ONE, None)
        again = [(_ONE, _ONE, None), (_ONE, _SPARE, None), clear]
        return [minus, (arg, _ONE, None), *again]
    return [
        (arg, _ZERO, to[1]),
        (_ZERO, _ZERO, None),
        (arg, _ONE, None),
        (_ONE, _ONE, None),
        (_SPARE, _UNIT, None),
        (_ONE, _SPARE, None),
        clear,
        (_SPARE, _UNIT, None),
        clear,
    ]


_STORES: dict[str, Callable[[str, int, list[int]], _Code]] = {
    "a": _keep_first,
    "b": _keep_second,
    "ab": _keep_both,
}


def compile_machine(
    machine: Machine,
    start: tuple[int, int],
    store: str = "a",
    *,
    indirect: bool = False,
) -> str:
    """Return the program: each state takes as many cells, and the data follow."""
    codes: list[_Code] = []
    for op, arg, *to in machine:
        code = (
            [(-3, _DIGITS + arg, None)] if op == "out" else _STORES[store](op, arg, to)
        )
        codes.append([*code, (_ZERO, _ZERO, to[0])])
    width = 3 * max(map(len, codes))
    size = width * len(machine)
    data = [*start, *_DATA]

    def holding(value: int) -> int:
        """Return a cell that holds ``value``."""
        data.append(value)
        return size + len(data) - 1

    cells: list[int] = []
    for state, code in enumerate(codes):
        here = width * state
        for at, (*operands, to) in enumerate(code):
            for operand in operands:
                address = operand if operand < 0 else size + operand
                cells.append(holding(address) if indirect else address)
            following = here + 3 * at + 3
            if to is None:
                cells.append(holding(following))
            elif to < 0:  # past the next instruction
                cells.append(holding(following + 3))
            else:
                cells.append(holding(-1 if to == len(machine) else width * to))
        cells += [0] * (width - 3 * len(code))
    return " ".join(map(str, [*cells, *data]))


@pytest.mark.parametrize("indirect", [False, True])
@pytest.mark.parametrize("store", ["a", "b", "ab"])
def test_compiled_two_counter_machines_agree_with_a_simulator(
    store: str, *, indirect: bool
) -> None:
    check_compiler(
        lambda machine, start: compile_machine(
            machine, start, store, indirect=indirect
        ),
        lambda code: run_program(run, code, store=store, indirect=indirect),
        count=60,
    )


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("S*bleq", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(
        lambda machine, _start: subtract_machine.lower(
            machine,
            lambda take, off, to: (off, take, to),
            lambda cell: (-3, cell),
            held=True,
        ),
        lambda code: run_program(run, code),
    )


def _load(code: str) -> _Machine:
    return _Machine(code, ScriptedIO(""))


@pytest.mark.medium
def test_two_numbers_grow_and_no_other() -> None:
    check_two_numbers(compile_machine, _load, count=4)


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(
        lambda machine, _start: subtract_machine.lower(
            machine,
            lambda take, off, to: (off, take, to),
            lambda cell: (-3, cell),
            held=True,
        ),
        "S*bleq",
    )
    assert second == 2 * first
