"""Two-counter machines in Whitespace: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import random

import pytest

from esolangs.languages.whitespace.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    check_short,
)
from tests.support.two_stacks import check_stacks, extra_steps


def _number(value: int) -> str:
    return " " + f"{value:b}".translate({48: " ", 49: "\t"}) + "\n"


def _label(value: int) -> str:
    return _number(value)


def _add(counter: int, value: int) -> str:
    """Return code that adds ``value``, or takes off ``-value``."""
    push = "  " + _number(counter)
    step = "  " + _number(abs(value)) + ("\t   " if value > 0 else "\t  \t")
    return push + push + "\t\t\t" + step + "\t\t "


def _times(counter: int, how: str, value: int) -> str:
    """Return code that sets a counter ``c`` to ``2 c`` or ``c / 2``, plus ``value``."""
    push = "  " + _number(counter)
    step = "  " + _number(2) + how + "  " + _number(value) + "\t   "
    return push + push + "\t\t\t" + step + "\t\t "


def compile_number(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program without the heap: the stack has ``2^a 3^b`` at the bottom."""

    def push(value: int) -> str:
        return "  " + _number(value)

    def jump(state: int, how: str = " \n") -> str:
        return "\n" + how + _label(state)

    code = [push(2 ** start[0] * 3 ** start[1])]
    for state, (op, arg, *to) in enumerate(machine):
        prime = push(2 + arg)
        code.append(jump(state, "  "))
        if op == "out":
            code.append(push(arg) + "\t\n \t" + jump(to[0]))
        elif op == "inc":
            code.append(prime + "\t  \n" + jump(to[0]))
        else:
            even = len(machine) + 1 + state
            code.append(" \n " + prime + "\t \t\t" + jump(even, "\t "))
            code.append(jump(to[1]) + jump(even, "  "))
            code.append(prime + "\t \t " + jump(to[0]))
    return "".join([*code, jump(len(machine), "  "), "\n\n\n"])


def _push(value: int) -> str:
    sign = "\t" if value < 0 else " "
    return "  " + sign + _number(abs(value))[1:]


_DUP, _SWAP, _TOP = " \n ", " \n\t", " \n\n"
_PLUS, _MINUS, _MUL, _DIV, _MOD = (
    "\t " + how for how in ("  ", " \t", " \n", "\t ", "\t\t")
)
_RETURN = "\n\t\n"


def _jump(label: int, how: str = " \n") -> str:
    return "\n" + how + _label(label)


def _divides(prime: int, at: int) -> str:
    """Return a subroutine at ``at`` that puts 0 above ``N`` iff ``prime`` divides.

    It takes ``prime`` off and calls itself, and adds it again after the call.
    """
    none, less, yes = at + 1, at + 2, at + 3
    code = _jump(at, "  ") + _DUP + _jump(none, "\t ") + _DUP + _jump(less, "\t\t")
    code += _push(prime) + _MINUS + _jump(at, " \t") + _jump(yes, "\t ")
    code += _push(prime) + _PLUS + _push(1) + _RETURN
    code += _jump(yes, "  ") + _push(prime) + _PLUS + _push(0) + _RETURN
    code += _jump(none, "  ") + _push(0) + _RETURN
    return code + _jump(less, "  ") + _push(1) + _RETURN


def compile_calls(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program whose stack has ``2^a 3^b`` and at most one item above."""
    size = len(machine)
    tests = [2 * size + 1, 2 * size + 5]
    code = [_push(2 ** start[0] * 3 ** start[1])]
    for state, (op, arg, *to) in enumerate(machine):
        code.append(_jump(state, "  "))
        if op == "out":
            code.append(_push(arg) + "\t\n \t" + _jump(to[0]))
        elif op == "inc":
            code.append(_push(2 + arg) + _MUL + _jump(to[0]))
        else:
            even = size + 1 + state
            code.append(_jump(tests[arg], " \t") + _jump(even, "\t ") + _jump(to[1]))
            code.append(_jump(even, "  ") + _push(2 + arg) + _DIV + _jump(to[0]))
    code += [_jump(size, "  "), "\n\n\n", _divides(2, tests[0]), _divides(3, tests[1])]
    return "".join(code)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: heap cells 0 and 1 are the counters."""

    def jump(state: int, how: str = " \n") -> str:
        return "\n" + how + _label(state)

    code = [_add(counter, value) for counter, value in enumerate(start) if value]
    for state, (op, arg, *to) in enumerate(machine):
        code.append(jump(state, "  "))
        if op == "out":
            code.append("  " + _number(arg) + "\t\n \t" + jump(to[0]))
        elif op == "inc":
            code.append(_add(arg, 1) + jump(to[0]))
        elif op == "push":
            # A bit on a stack ``n`` makes it ``2 n + 1`` or ``2 n + 2``.
            code.append(_times(arg, "\t  \n", 1 + to[1]) + jump(to[0]))
        elif op == "pop":
            read = "  " + _number(arg) + "\t\t\t"
            odd = len(machine) + 1 + state
            halve = _times(arg, "\t \t ", 0)
            code.append(read + jump(to[2], "\t ") + _add(arg, -1) + read)
            code.append("  " + _number(2) + "\t \t\t" + jump(odd, "\t "))
            code.append(halve + jump(to[0]) + jump(odd, "  ") + halve + jump(to[1]))
        else:
            read = "  " + _number(arg) + "\t\t\t"
            code.append(read + jump(to[1], "\t ") + _add(arg, -1) + jump(to[0]))
    return "".join([*code, jump(len(machine), "  "), "\n\n\n"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Whitespace", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_machine, _run)


def test_one_number_is_enough() -> None:
    check_compiler(compile_number, _run)


def _heights(code: str) -> tuple[str, int]:
    """Return what a program prints and the most items that its stack holds."""
    io = ScriptedIO()
    machine, most = _Machine(code, io), 0
    while not machine.halted:
        machine.step()
        most = max(most, len(machine.stack))
    assert not machine.heap
    return io.getvalue(), most


def test_a_stack_of_two_is_enough_with_calls() -> None:
    """The control is the program without calls, whose stack holds three."""
    for compiler, height in ((compile_calls, 2), (compile_number, 3)):
        tallest = set()

        def shown(code: str, tallest: set[int] = tallest) -> str:
            printed, most = _heights(code)
            tallest.add(most)
            return printed

        check_short(compiler, shown, count=150, printing=False)
        assert max(tallest) == height


def _blocks(rng: random.Random, size: int) -> str:
    """Return a program without calls that keeps its stack within two items."""
    code = []
    for nth in range(size):
        code.append(_jump(nth, "  "))
        for _ in range(rng.randint(1, 3)):
            value = rng.choice([-3, -2, -1, 1, 2, 3, 5])
            how = rng.choice([_PLUS, _MINUS, _MUL, _DIV, _DIV])
            swap = _SWAP if how in (_PLUS, _MINUS, _MUL) and rng.random() < 0.4 else ""
            code.append(_push(value) + swap + how)
        if rng.random() < 0.1:
            code.append(_DUP + _MUL)
        code += [_DUP + _jump(rng.randrange(size), how) for how in ("\t ", "\t\t")]
        code.append(_jump(rng.randrange(size)))
    return "".join(code)


def _places(code: str, start: int, steps: int, least: int) -> list[int]:
    """Return the places that a run goes through while its number is large."""
    machine = _Machine(_push(start) + code, ScriptedIO())
    places = []
    for _ in range(steps):
        machine.step()
        number = machine.stack[0]
        assert isinstance(number, int)
        if not least < abs(number) < 1 << 4000:
            break
        assert len(machine.stack) <= 2
        places.append(machine.pc)
    return places


def test_a_stack_of_two_without_calls_cannot_tell_large_numbers_apart() -> None:
    """The control has three items, and tells odd from even."""
    rng = random.Random(0)
    long = 0
    for _ in range(300):
        code = _blocks(rng, 5)
        sign = rng.choice([1, -1])
        runs = [
            _places(code, sign * rng.randrange(10**80, 10**81), 400, 10**9)
            for _ in range(2)
        ]
        shared = min(map(len, runs))
        assert runs[0][:shared] == runs[1][:shared]
        long += shared > 100
    assert long > 50
    parity = _DUP + _push(2) + _MOD + _jump(0, "\t ") + _jump(1)
    parity += _jump(0, "  ") + _push(1) + _PLUS + _jump(1, "  ") + _push(2) + _MUL
    machines = [_Machine(_push(10**80 + odd) + parity, ScriptedIO()) for odd in (0, 1)]
    places: list[list[int]] = [[], []]
    for machine, seen in zip(machines, places, strict=True):
        while not machine.halted:
            machine.step()
            seen.append(machine.pc)
    assert places[0] != places[1]


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_machine, "Whitespace")
    assert second == 2 * first
