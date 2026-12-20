"""Two-counter machines in Whitespace: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.whitespace.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless
from tests.support.two_stacks import check_stacks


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
