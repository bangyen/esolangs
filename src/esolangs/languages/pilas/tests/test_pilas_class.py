"""Two-counter machines in Pilas: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.pilas.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, whose lines keep in step.

    The first stack is counter 0 and the state, the second counter 1.
    """
    lines = ["", ""]

    def both(top: str = "", bottom: str = "") -> None:
        width = max(len(top), len(bottom))
        lines[0] += top.ljust(width)
        lines[1] += bottom.ljust(width)

    def on(stack: int, code: str) -> None:
        both(*((code, "") if stack == 0 else ("", code)))

    def add(value: int) -> str:
        sign = "+" if value > 0 else "-"
        nines, rest = divmod(abs(value), 9)
        return f"9{sign}" * nines + (f"{rest}{sign}" if rest else "")

    def begin(stack: int) -> None:
        """Run what follows, up to ``close``, if the top of a stack is 0."""
        on(stack, ":~")
        both("{", "{")

    def close() -> None:
        both("1", "1")
        both("}", "}")

    both(f"0{add(start[0])}0", f"0{add(start[1])}")
    both("0", "0")
    both("{", "{")
    for state, (op, arg, *to) in enumerate(machine):
        on(0, ":" + add(-state) if state else ":")
        begin(0)
        go, *other = to
        if op == "out":
            on(0, f"0{add(48 + arg)}." + add(go - state))
        else:
            # The state waits on the other counter's stack.
            if arg == 0:
                on(0, "~")
            on(1 - arg, add(go - state))
            on(arg, "1+" if op == "inc" else "1-")
            if op == "dec":
                on(arg, ":1+")
                begin(arg)
                on(arg, "1+")
                on(1 - arg, add(other[0] - go))
                close()
            if arg == 0:
                on(1, "~")
        close()
    # Go on unless this is the halting state.
    both(":" + add(-len(machine)), "0")
    begin(0)
    on(1, "1+")
    close()
    on(1, ":~")
    both("}", "}")
    return "\n".join(lines)


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Pilas", compile_machine)
