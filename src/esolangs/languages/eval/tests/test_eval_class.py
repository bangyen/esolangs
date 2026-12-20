"""Two-counter machines in Eval: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from esolangs.languages.eval.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
)
from tests.support.two_stacks import check_stacks


def compile_stacks(machine: Machine, _start: tuple[int, int]) -> str:
    """Return the program for two stacks, which are the ends of the right one.

    It has a 1 for a 1, a 2 for a 0, and one 0 between them.
    """
    halt = len(machine)
    last = halt + sum(op == "pop" for op, *_ in machine)

    def go(here: int, to: int) -> str:
        return "=" * (here - to) if to < here else "~=~" * (to - here)

    def test(nonzero: str, zero: str) -> str:
        """Run one of two, by the top; each leaves a 0 for the next ``?``."""
        return f"^=`{nonzero}0`~=~?!=`{zero}0`~=~?!;"

    codes, more = [], []
    for state, (op, arg, *to) in enumerate(machine):
        turn = "*" * arg

        def leave(to: int, turn: str = turn) -> str:
            return f"{turn}~{go(last, to)}"

        there = f"{go(state, last)}~{turn}"
        if op == "out":
            code = f"0{'+' * arg}.{go(state, to[0])}"
        elif op == "push":
            code = f"{there}0{'+' * (2 - to[1])}{leave(to[0])}"
        else:
            # Take 1 off, and let another state tell a 1 from a 2.
            then = halt + 1 + len(more)
            code = there + test("-" + leave(then), leave(to[2]))
            other = test(";" + leave(to[1]), ";" + leave(to[0]))
            more.append(f"{go(then, last)}~{turn}{other}")
        codes.append(code)
    strings = [f'"{code}^!"' for code in codes]
    others = [f'"{code}^!"' for code in more]
    return "".join([*strings, '""', *others, "0", go(last + 1, 0), "^!"])


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: a string for each state, then the counters, in a row.

    The left stack holds the row up to the place in use, and the right one the rest.
    A state's string runs with itself on top of the left stack.
    """
    count = len(machine) + 1

    def go(here: int, to: int) -> str:
        return "=" * (here - to) if to < here else "~=~" * (to - here)

    codes = []
    for state, (op, arg, *to) in enumerate(machine):
        at = count + arg
        if op == "out":
            code = f"0{'+' * arg}.{go(state, to[0])}"
        elif op == "inc":
            code = f"{go(state, at)}+{go(at, to[0])}"
        else:
            # Each inner string leaves a 0 for the other, or for the ``;``.  A
            # backquote in a string is a quote.
            code = f"{go(state, at)}^=`-{go(at, to[0])}0`~=~?!=`{go(at, to[1])}0`~=~?!;"
        codes.append(f'"{code}^!"')
    counters = ["0" + "+" * value for value in start]
    return "".join([*codes, '""', *counters, go(count + 1, 0), "^!"])


_run = native_runner(run)


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, _run)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Eval", compile_machine)


def test_two_stacks_agree_with_a_simulator() -> None:
    check_stacks(compile_stacks, _run)
