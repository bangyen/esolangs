"""Two-counter machines, which the Turing-completeness proofs compile from.

A program is a list of states, run from state 0; going past the last one halts.
``("inc", c, j)`` adds one to counter ``c``.  ``("dec", c, j, k)`` takes one off
and goes to ``j``, or goes to ``k`` if the counter is 0.  ``("out", d, j)``
prints the digit ``d``.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from esolangs import ExecutionBudgetError, ExecutionLimits, Language

#: :mod:`tests.support.two_stacks` adds two more kinds, of which one has five parts.
type Op = (
    tuple[str, int, int] | tuple[str, int, int, int] | tuple[str, int, int, int, int]
)
type Machine = list[Op]
#: Returns a program as its language's runner takes it, text or not.
type Compiler = Callable[[Machine, tuple[int, int]], Any]

#: Doubles counter 0 into counter 1.
DOUBLE: Machine = [("dec", 0, 1, 3), ("inc", 1, 2), ("inc", 1, 0)]
#: Moves counter 0 into counter 1 and back, forever.
SPIN: Machine = [("dec", 0, 1, 2), ("inc", 1, 0), ("dec", 1, 3, 0), ("inc", 0, 2)]


def reporting(machine: Machine) -> Machine:
    """Return ``machine`` printing its halting counters as 1^a 0 1^b."""
    n = len(machine)
    return [
        *machine,
        ("dec", 0, n + 1, n + 2),
        ("out", 1, n),
        ("out", 0, n + 3),
        ("dec", 1, n + 4, n + 5),
        ("out", 1, n + 3),
    ]


#: Adds to counter 0 forever, for a language whose run ends when a state repeats.
GROW: Machine = [("inc", 0, 0)]


#: How many states ``reporting`` adds, for a compiler that shows the counters itself.
REPORTING = 5


def simulate(machine: Machine, start: tuple[int, int], cap: int) -> str | None:
    """Return what the machine prints, or None if it is still running at ``cap``."""
    counters, state, out = list(start), 0, ""
    for _ in range(cap):
        if state == len(machine):
            return out
        op, arg, *targets = machine[state]
        taken = op == "dec" and not counters[arg]
        if op == "out":
            out += str(arg)
        elif not taken:
            counters[arg] += 1 if op == "inc" else -1
        state = targets[taken]
    return None


def _random(rng: random.Random) -> tuple[Machine, tuple[int, int]]:
    size = rng.randint(2, 6)
    to = [rng.randrange(size + 1) for _ in range(2 * size)]
    machine: Machine = [
        ("inc", rng.randrange(2), to[2 * i])
        if rng.random() < 0.4
        else ("dec", rng.randrange(2), to[2 * i], to[2 * i + 1])
        for i in range(size)
    ]
    return machine, (rng.randint(0, 6), rng.randint(0, 6))


def check_compiler(
    compiler: Compiler, run: Callable[[Any], str], *, count: int = 300
) -> None:
    """Require compiled machines to print what the simulator does.

    The control is the same machine started with one more in counter 0.
    """
    rng = random.Random(0)
    cases = [(DOUBLE, (12, 0)), *(_random(rng) for _ in range(count))]
    halted = moved = 0
    for plain, start in cases:
        machine = reporting(plain)
        expected = simulate(machine, start, 300)
        if expected is None:
            continue
        halted += 1
        assert run(compiler(machine, start)) == expected, (machine, start)
        moved += simulate(machine, (start[0] + 1, start[1]), 300) != expected
    assert halted > count // 3
    assert moved > count // 10


def short_cases(
    count: int, *, printing: bool = True
) -> list[tuple[Machine, tuple[int, int], str]]:
    """Return small machines that halt within 6 steps, and what they print.

    Each prints something else if counter 0 starts at 1 instead of 0, or 0 of 1.
    Without ``printing`` they only report their counters.
    """
    rng = random.Random(0)
    kinds = ("inc", "dec", "dec", *(("out",) if printing else ()))
    cases: list[tuple[Machine, tuple[int, int], str]] = []
    while len(cases) < count:
        size = rng.randint(2, 4)
        machine: Machine = []
        for _ in range(size):
            kind, which = rng.choice(kinds), rng.randrange(2)
            go, other = rng.randrange(size + 1), rng.randrange(size + 1)
            machine.append(
                (kind, which, go, other) if kind == "dec" else (kind, which, go)
            )
        start = (rng.randint(0, 1), rng.randint(0, 1))
        if simulate(machine, start, 6) is None:
            continue
        if not printing:
            machine = reporting(machine)
        expected = simulate(machine, start, 50)
        if expected and simulate(machine, (1 - start[0], start[1]), 50) != expected:
            cases.append((machine, start, expected))
    return cases


def check_short(
    compiler: Compiler,
    run: Callable[[Any], str],
    *,
    count: int,
    printing: bool = True,
) -> None:
    """``check_compiler`` for a language whose compiled machines run slowly."""
    for machine, start, expected in short_cases(count, printing=printing):
        assert run(compiler(machine, start)) == expected, (machine, start)


def check_endless(
    name: str,
    compiler: Compiler,
    *,
    steps: int = 20_000,
    output: str | None = "",
    stdin: str = "",
    plain: Machine = SPIN,
) -> None:
    """Require a machine that never halts to exhaust a budget, printing ``output``.

    None allows any output.
    """
    machine = reporting(plain)
    assert simulate(machine, (2, 0), 5000) is None
    result = Language(name).run(
        compiler(machine, (2, 0)),
        stdin=stdin,
        limits=ExecutionLimits(max_steps=steps),
    )
    assert isinstance(result.error, ExecutionBudgetError), result
    if output is not None:
        assert result.observation.output == output
