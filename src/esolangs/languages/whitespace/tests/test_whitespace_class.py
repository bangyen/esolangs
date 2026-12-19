"""Two-counter machines in Whitespace: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.whitespace.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless


def _number(value: int) -> str:
    return " " + f"{value:b}".translate({48: " ", 49: "\t"}) + "\n"


def _label(value: int) -> str:
    return _number(value)


def _add(counter: int, value: int) -> str:
    """Return code that adds ``value``, or takes off ``-value``."""
    push = "  " + _number(counter)
    step = "  " + _number(abs(value)) + ("\t   " if value > 0 else "\t  \t")
    return push + push + "\t\t\t" + step + "\t\t "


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
        else:
            read = "  " + _number(arg) + "\t\t\t"
            code.append(read + jump(to[1], "\t ") + _add(arg, -1) + jump(to[0]))
    return "".join([*code, jump(len(machine), "  "), "\n\n\n"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Whitespace", compile_machine)
