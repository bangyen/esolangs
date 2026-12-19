"""Two-counter machines, which the Turing-completeness proofs compile from.

A program is a list of states, run from state 0; going past the last one halts.
``("inc", c, j)`` adds one to counter ``c``.  ``("dec", c, j, k)`` takes one off
and goes to ``j``, or goes to ``k`` if the counter is 0.  ``("out", d, j)``
prints the digit ``d``.
"""

from __future__ import annotations

import random
from collections.abc import Callable

from esolangs import ExecutionBudgetError, ExecutionLimits, Language

type Op = tuple[str, int, int] | tuple[str, int, int, int]
type Machine = list[Op]
type Compiler = Callable[[Machine, tuple[int, int]], str]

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
    compiler: Compiler, run: Callable[[str], str], *, count: int = 300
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


def check_endless(name: str, compiler: Compiler) -> None:
    """Require a machine that never halts to exhaust a budget in silence."""
    machine = reporting(SPIN)
    assert simulate(machine, (2, 0), 5000) is None
    result = Language(name).run(
        compiler(machine, (2, 0)), limits=ExecutionLimits(max_steps=20_000)
    )
    assert isinstance(result.error, ExecutionBudgetError), result
    assert result.observation.output == ""
