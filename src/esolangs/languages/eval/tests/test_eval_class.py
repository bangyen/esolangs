"""Two-counter machines in Eval: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from esolangs.languages.eval.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    Machine,
    check_compiler,
    check_endless,
    grown,
)
from tests.support.cyclic_words import check_cyclic
from tests.support.two_stacks import check_stacks, extra_steps, reversal


def _test(nonzero: str, zero: str) -> str:
    """Run one of two by the top, which stays; each leaves a 0 for the next ``?``.

    The top waits on the other stack, over what is there.
    """
    return f"^=`{nonzero}0`~=~?!=`{zero}0`~=~?!;"


def compile_cyclic(productions: Sequence[str], word: str) -> str:
    """Return a program that prints the bits a cyclic tag system reads.

    The word is on the left stack, read from the top, with a 0 under it: a 0 is 1
    and a 1 is 2.  The right stack holds the string that runs a round of the
    productions, which calls itself last, unless the word is empty.
    """

    def push(bits: str) -> str:
        return "".join("0" + "+" * (1 + int(bit)) for bit in bits)

    def append(production: str) -> str:
        return f"*;{push(production)}0*"

    # The first test prints a bit and makes it 0 or 1, and leaves a 0 on the
    # empty word's 0; the second takes it off, and appends after a 1.
    rounds = "".join(
        _test("-^.", "0") + _test(f";{append(production)}", ";")
        for production in productions
    )
    again = "~^~^=~?!"
    return f'0{push(word[::-1])}~"~{rounds}{again}"^!'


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


def _most(program: _Machine, most: list[int]) -> None:
    """Run ``program``, raising ``most``: the stacks' heights, the largest number on
    the left one, and the calls that have more to run."""
    while not program.halted:
        program.step()
        left, right = program.stk
        numbers = [abs(value) for value in left if isinstance(value, int)]
        waiting = sum(at < len(text) for text, at in program.frames)
        now = [len(left), len(right), max(numbers, default=0), waiting]
        most[:] = map(max, most, now)


def test_one_stack_runs_cyclic_tag_systems() -> None:
    """The right stack holds at most three, the left only 0, 1 and 2."""
    most = [0, 0, 0, 0]

    def read(productions: Sequence[str], word: str) -> str:
        program = _Machine(compile_cyclic(productions, word), ScriptedIO())
        _most(program, most)
        output = program.io.getvalue()  # type: ignore[attr-defined]
        return "".join(output.split())

    check_cyclic(read)
    assert most[1:] == [3, 2, 2], most


def test_the_other_compilers_need_more() -> None:
    """Controls: the counters are large numbers, and the states' strings make a
    stack of a height that grows with the machine."""
    most = [0, 0, 0, 0]
    _most(_Machine(compile_machine(grown([], 7), (1, 0)), ScriptedIO()), most)
    assert most[2] == 128
    most = [0, 0, 0, 0]
    _most(_Machine(compile_stacks(reversal("1011001110"), (0, 0)), ScriptedIO()), most)
    assert most[:3] == [18, 16, 2]


@pytest.mark.medium
def test_a_bit_costs_the_same_on_a_higher_stack() -> None:
    first, second = extra_steps(compile_stacks, "Eval")
    assert second == 2 * first
