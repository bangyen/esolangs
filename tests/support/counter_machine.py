"""Two-counter machines, which the Turing-completeness proofs compile from.

A program is a list of states, run from state 0; going past the last one halts.
``("inc", c, j)`` adds one to counter ``c``.  ``("dec", c, j, k)`` takes one off
and goes to ``j``, or goes to ``k`` if the counter is 0.  ``("out", d, j)``
prints the digit ``d``.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from math import isqrt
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

    The control is the same machine started with one more in counter 0: it
    must change many answers, and the first three changed are compiled too, so
    a compiler that ignores the start fails.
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
        later = (start[0] + 1, start[1])
        other = simulate(machine, later, 300)
        if other != expected:
            if other is not None and moved < 3:
                assert run(compiler(machine, later)) == other, (machine, later)
            moved += 1
    assert halted > count // 3
    assert moved > count // 10


def check_short(
    compiler: Compiler,
    run: Callable[[Any], str],
    *,
    count: int,
    printing: bool = True,
) -> None:
    """``check_compiler`` for a language whose compiled machines run slowly.

    The machines halt within 6 steps, and each prints something else if counter 0
    starts at 1 instead of 0, or 0 of 1.  Without ``printing`` they only report.
    """
    rng = random.Random(0)
    kinds = ("inc", "dec", "dec", *(("out",) if printing else ()))
    while count:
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
            assert run(compiler(machine, start)) == expected, (machine, start)
            count -= 1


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


def prime_rules(
    machine: Machine, start: tuple[int, int]
) -> tuple[list[tuple[int, int]], int, int]:
    """Return rules on one number, the prime of the halt, and the first number.

    The number is ``3^x 5^y`` times a prime for the state.  A rule ``(q, p)`` makes
    it ``n p / q`` where ``q`` divides it.  They run in order, over and over.
    ``machine`` is what ``reporting`` returned, and what that added is left out.
    """
    machine = machine[:-REPORTING]
    size = len(machine)
    # State ``s`` has a second prime, for a decrement that stays in it.
    primes = [
        n
        for n in range(7, 40 * size + 40)
        if all(n % d for d in range(2, isqrt(n) + 1))
    ]
    again = primes[size + 1 :]
    rules = []
    for state, (op, arg, *to) in enumerate(machine):
        here, counter = primes[state], 3 + 2 * arg
        first, *other = (primes[min(j, size)] for j in to)
        if op == "inc":
            rules.append((here, first * counter))
            continue
        stays = first == here
        rules.append((here * counter, again[state] if stays else first))
        rules.append((here, other[0]))
        if stays:
            rules.append((again[state], here))
    rules = [(old, new) for old, new in rules if old != new]
    return rules, primes[size], 3 ** start[0] * 5 ** start[1] * primes[0]


def prime_counters(value: int) -> str:
    """Return the counters of ``2^k 3^x 5^y`` as ``reporting`` prints them."""
    counts = []
    for prime in (2, 3, 5):
        counts.append(0)
        while value % prime == 0:
            value //= prime
            counts[-1] += 1
    assert value == 1
    return "1" * counts[1] + "0" + "1" * counts[2]


def _two_numbers(values: list[int], bound: int, constants: set[int]) -> bool:
    """Return whether each value is near ``a x + b y`` for two of them.

    Values in ``constants``, those the program starts with, are left out.
    """
    large = sorted({abs(n) for n in values if abs(n) > bound} - constants)
    if len(large) <= 2:
        return True
    near = range(-2, 3)
    return any(
        all(
            any(abs(n - a * x - b * y) <= bound for a in near for b in near)
            for n in large
        )
        for x in large
        for y in large
    )


def grown(machine: Machine, doublings: int = 12) -> Machine:
    """Return the machine after one that doubles counter 0 ``doublings`` times."""
    size = 3 * doublings
    out: Machine = []
    for step in range(doublings):
        here, there = step % 2, 1 - step % 2
        at = 3 * step
        out += [
            ("dec", here, at + 1, at + 3),
            ("inc", there, at + 2),
            ("inc", there, at),
        ]
    if doublings % 2:
        # Move the doubled counter back.
        out += [("dec", 1, size + 1, size + 2), ("inc", 0, size)]
        size += 2
    return out + [
        (op, arg, *(target + size for target in to))  # type: ignore[misc]
        for op, arg, *to in machine
    ]


def check_two_numbers(
    compiler: Compiler,
    load: Callable[[Any], Any],
    *,
    count: int = 8,
    machines: list[Machine] | None = None,
    steps: int = 60_000,
    bound: int = 100,
    starts: tuple[int, int] = (16, 64),
    doublings: int = 7,
) -> None:
    """Require every value but two to stay near a sum of small multiples of those.

    ``load`` gives a machine whose ``memory`` lists its values.  The machines
    first double counter 0 ``doublings`` times, from each of ``starts``.  Values
    that the program starts with are left out, and a value may be off by
    ``bound``.  There are about as many values either way: they are read every
    64 steps, so the most can be a few off.
    """
    rng = random.Random(3)
    for plain in machines or [_random(rng)[0] for _ in range(count)]:
        sizes = []
        for first in starts:
            program = load(compiler(grown(plain, doublings), (first, 0)))
            constants = {abs(n) for n in program.memory}
            size = 0
            for at in range(steps):
                if program.halted:
                    break
                program.step()
                if at % 64 == 0:
                    values = list(program.memory)
                    size = max(size, len(values))
                    assert _two_numbers(values, bound, constants), (plain, values)
            sizes.append(size)
        assert sizes[1] <= sizes[0] + 16, f"{plain}: {sizes} values"
