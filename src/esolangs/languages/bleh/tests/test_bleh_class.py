"""Two-counter machines in Bleh: docs/proofs/bleh-turing-complete.md."""

from __future__ import annotations

import random

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.bleh.interpreter import run
from esolangs.runtime.io import ScriptedIO

#: A machine: per state, the counter, then the next state after an increment, or
#: the next states after a decrement and on zero.  Past the last state it halts.
type _Machine = list[tuple[int, int] | tuple[int, int, int]]

#: Doubles counter 0 into counter 1: 0 -> (1 or halt), 1 and 2 add two.
DOUBLE: _Machine = [(0, 1, 3), (1, 2), (1, 0)]
#: Moves counter 0 into 1, then back, forever.
SPIN: _Machine = [(0, 1, 2), (1, 0), (1, 3, 0), (0, 2)]


def compile_machine(machine: _Machine, start: tuple[int, int]) -> str:
    """Return the Bleh program; it prints the halting counters as 1^a 0 1^b."""
    a, b = ("1" * value or "[]" for value in start)
    lines = ["^: std::io;", f"main : = s0({a}, {b});"]
    for state, (counter, *targets) in enumerate(machine):
        if len(targets) == 1:
            grown = ("[1, a], b", "a, [1, b]")[counter]
            lines.append(f"s{state} : a, b = s{targets[0]}({grown});")
        else:
            some = ("[_, a..], b", "a, [_, b..]")[counter]
            none = ("[], b", "a, []")[counter]
            lines.append(
                f"s{state} : {some} = s{targets[0]}(a, b)"
                f" : {none} = s{targets[1]}({none});"
            )
    lines.append(f"s{len(machine)} : a, b = io::debug(a, 0, b);")
    return "\n".join(lines)


def simulate(machine: _Machine, start: tuple[int, int], cap: int) -> str | None:
    """Return the halting counters as the program prints them, or None at the cap."""
    counters, state = list(start), 0
    for _ in range(cap):
        if state == len(machine):
            return "1" * counters[0] + "0" + "1" * counters[1]
        counter, *targets = machine[state]
        if len(targets) == 1:
            counters[counter] += 1
            state = targets[0]
        elif counters[counter]:
            counters[counter] -= 1
            state = targets[0]
        else:
            state = targets[1]
    return None


def _out(code: str) -> str:
    io = ScriptedIO()
    run(code, io)
    return io.getvalue()


def test_compiled_two_counter_machines_halt_on_the_same_counters() -> None:
    assert _out(compile_machine(DOUBLE, (40, 0))) == "0" + "1" * 80
    rng = random.Random(0)
    agreed = moved = 0
    for _ in range(1500):
        size = rng.randint(2, 6)
        machine: _Machine = [
            (rng.randrange(2), rng.randrange(size + 1))
            if rng.random() < 0.4
            else (rng.randrange(2), rng.randrange(size + 1), rng.randrange(size + 1))
            for _ in range(size)
        ]
        start = rng.randint(0, 6), rng.randint(0, 6)
        expected = simulate(machine, start, 300)
        if expected is not None:
            assert _out(compile_machine(machine, start)) == expected, (machine, start)
            agreed += 1
            # Control: one more in counter 0 must show.
            moved += simulate(machine, (start[0] + 1, start[1]), 300) != expected
    assert agreed > 700
    assert moved > 100


def test_a_machine_that_never_halts_never_returns() -> None:
    assert simulate(SPIN, (2, 0), 5000) is None
    result = Language("Bleh").run(
        compile_machine(SPIN, (2, 0)), limits=ExecutionLimits(max_steps=5000)
    )
    assert isinstance(result.error, ExecutionBudgetError), result
    assert result.observation.output == ""
