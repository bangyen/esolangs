"""Machines with two stacks of bits, which run Turing machines at once.

They are in the form of :mod:`tests.support.counter_machine`, with two more states.
``("push", c, j, bit)`` puts a bit on stack ``c`` and goes to ``j``.
``("pop", c, j, k, m)`` takes one off and goes to ``j`` if it is 1 and to ``k`` if it
is 0, or goes to ``m`` if there is none.  Both stacks start empty, so a compiler is
called with the start ``(0, 0)``.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from esolangs import ExecutionLimits, Language
from tests.support.counter_machine import REPORTING, Compiler, Machine

#: As counters, the stacks for this many bits would be at about ``2 ** LONG``.
LONG = 24


def number(stack: str) -> int:
    """Return a stack as a number: ``b`` on top of ``n`` is ``2 n + 1 + b``."""
    value = 0
    for bit in stack:
        value = 2 * value + 1 + int(bit)
    return value


def has_stacks(machine: Machine) -> bool:
    """Return whether a machine has stacks for its counters."""
    return any(op in ("push", "pop") for op, *_ in machine)


def simulate(machine: Machine, cap: int) -> tuple[str, list[str]] | None:
    """Return what is printed and the stacks, top last, or None at the ``cap``."""
    stacks, state, out = ["", ""], 0, ""
    for _ in range(cap):
        if state == len(machine):
            return out, stacks
        op, arg, *to = machine[state]
        if op == "push":
            stacks[arg] += str(to[1])
        elif op == "out":
            out += str(arg)
        state = to[0]
        if op == "pop":
            stack = stacks[arg]
            state = to[2] if not stack else to[1 - int(stack[-1])]
            stacks[arg] = stack[:-1]
    return None


def reversal(bits: str) -> Machine:
    """Return a machine that pushes the bits, moves them over and pushes a 0."""
    size = len(bits)
    return [
        *(("push", 0, at + 1, int(bit)) for at, bit in enumerate(bits)),
        ("pop", 0, size + 1, size + 2, size + 3),
        ("push", 1, size, 1),
        ("push", 1, size, 0),
        ("push", 0, size + 4, 0),
    ]


def _random(rng: random.Random) -> Machine:
    size = rng.randint(3, 7)

    def go() -> int:
        return rng.randint(0, size)

    return [
        ("push", rng.randrange(2), go(), rng.randrange(2))
        if rng.random() < 0.55
        else ("pop", rng.randrange(2), go(), go(), go())
        for _ in range(size)
    ]


def random_machines(count: int, cap: int = 60, least: int = 6) -> list[Machine]:
    """Return machines that halt within ``cap`` steps, not ``least``, with two bits."""
    rng = random.Random(0)
    machines: list[Machine] = []
    while len(machines) < count:
        machine = _random(rng)
        ran = simulate(machine, cap)
        if ran and sum(map(len, ran[1])) >= 2 and simulate(machine, least) is None:
            machines.append(machine)
    return machines


def _reporting(machine: Machine) -> Machine:
    """Return ``machine`` printing both stacks, from the top."""
    for which in (0, 1):
        n = len(machine)
        machine = [
            *machine,
            ("pop", which, n + 1, n + 2, n + 3),
            ("out", 1, n),
            ("out", 0, n),
        ]
    return machine


def check_stacks(
    compiler: Compiler,
    run: Callable[[Any], str],
    *,
    count: int = 60,
    cap: int = 60,
    least: int = 6,
    long: int = LONG,
    final: Callable[[str, str], str] | None = None,
) -> None:
    """Require compiled machines to leave the stacks that the simulator does.

    The control exchanges the two kinds of bit that are pushed.  ``final`` gives what
    a program shows for two stacks, if its compiler does not print: such a compiler
    drops the states that report.
    """
    bits = "".join(random.Random(0).choices("01", k=long))
    machines = [reversal(bits), *random_machines(count, cap, least)]

    def expected(machine: Machine) -> str:
        ran = simulate(machine, 10 * long + cap)
        assert ran
        first, second = ran[1]
        return final(first, second) if final else first[::-1] + second[::-1]

    caught = 0
    for machine in machines:
        whole = [*machine, *[("out", 0, 0)] * REPORTING] if final else None
        shown = run(compiler(whole or _reporting(machine), (0, 0)))
        assert shown == expected(machine), machine
        swapped: Machine = [
            ("push", arg, to[0], 1 - to[1]) if op == "push" else (op, arg, *to)
            for op, arg, *to in machine
        ]
        caught += expected(swapped) != shown if simulate(swapped, 10 * cap) else 1
    assert caught > count // 2


def as_stacks(machine: Machine, start: tuple[int, int]) -> Machine:
    """Return the same machine with stacks of 1s for its counters, and no start."""
    first = sum(start)
    stacks: Machine = [("push", int(at >= start[0]), at + 1, 1) for at in range(first)]
    for op, arg, *to in machine:
        go = [first + state for state in to]
        if op == "inc":
            stacks.append(("push", arg, go[0], 1))
        elif op == "dec":
            stacks.append(("pop", arg, go[0], go[0], go[1]))
        elif op == "push":
            stacks.append((op, arg, go[0], to[1]))
        else:
            stacks.append((op, arg, *go))  # type: ignore[arg-type]
    return stacks


#: Heights at which ``extra_steps`` moves bits.
_HEIGHTS = (2, 4, 8)


def _moving(height: int, moves: int) -> Machine:
    """Return a machine that moves ``height`` bits to the other stack 1 or 3 times.

    Only where two states go next depends on these, so all have the same size.
    """
    tallest = _HEIGHTS[-1]
    halt = 9 + tallest
    machine: Machine = [("push", 0, 10, 0)]
    for move in range(3):
        at, stack = 1 + 3 * move, move % 2
        machine += [
            ("pop", stack, at + 1, at + 2, halt if move + 1 == moves else at + 3),
            ("push", 1 - stack, at, 1),
            ("push", 1 - stack, at, 0),
        ]
    for nth in range(1, tallest):
        machine.append(("push", 0, 10 + nth if nth + 1 < height else 1, nth % 2))
    return machine


def extra_steps(
    compiler: Callable[[Machine, tuple[int, int]], Any],
    name: str,
    *,
    final: bool = False,
    count: Callable[[Any], int] | None = None,
) -> tuple[int, int]:
    """Return how many more steps two moves take with 2 bits more, and with 4 more.

    A constant cost a step makes the second twice the first: docs/proofs/efficiency.md.
    The run with one move is taken off, so the setup cancels.  ``final`` is as for
    ``check_stacks``; ``count`` gives the steps of what the compiler returns, if
    that is not a program for ``name``.
    """
    reports: Machine = [("out", 0, 0)] * REPORTING if final else []

    def steps(height: int, moves: int) -> int:
        code = compiler([*_moving(height, moves), *reports], (0, 0))
        if count is not None:
            return count(code)
        result = Language(name).run(code, limits=ExecutionLimits(max_steps=10**7))
        assert result.error is None
        assert result.observation.steps is not None
        return result.observation.steps

    low, middle, high = (steps(height, 3) - steps(height, 1) for height in _HEIGHTS)
    return middle - low, high - middle


#: How many bits ``long_steps`` counts in.
_DIGITS = (4, 5, 6)


def _counting(digits: int) -> Machine:
    """Return a machine that counts to ``2 ** digits``, lowest bit on top.

    Only where one state goes next depends on ``digits``, so all have the same size.
    """
    loop = _DIGITS[-1]
    return [
        *(("push", 0, at + 1 if at + 1 != digits else loop, 0) for at in range(loop)),
        # The 1s on top go over as 0s, a 0 becomes a 1, and the 0s come back.
        ("pop", 0, loop + 1, loop + 2, loop + 5),
        ("push", 1, loop, 0),
        ("push", 0, loop + 3, 1),
        ("pop", 1, loop + 4, loop + 4, loop),
        ("push", 0, loop + 3, 0),
    ]


def long_steps(
    compiler: Callable[[Machine, tuple[int, int]], Any], name: str
) -> tuple[float, float]:
    """Return the steps for each one of the machine, in the 2nd and 3rd part of a run.

    Each part is as long as all before it.  So these differ if the cost grows with
    the time, which ``extra_steps`` is too short to show.
    """
    runs = []
    for digits in _DIGITS:
        machine = _counting(digits)
        length = next(t for t in range(10**4) if simulate(machine, t))
        result = Language(name).run(
            compiler(machine, (0, 0)), limits=ExecutionLimits(max_steps=10**7)
        )
        assert result.error is None
        assert result.observation.steps is not None
        runs.append((length, result.observation.steps))
    (t0, low), (t1, middle), (t2, high) = runs
    return (middle - low) / (t1 - t0), (high - middle) / (t2 - t1)
