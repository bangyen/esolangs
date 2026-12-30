"""Two-counter machines in REFRACTRAN: docs/proofs/turing-completeness.md."""

from __future__ import annotations

from collections.abc import Iterator
from functools import partial
from math import isqrt, prod

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.refractran.interpreter import run
from esolangs.languages.refractran.tests.oracle_checks import dump_integer
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
    check_short,
)

#: The powers of these primes are the history and the counters.
_HISTORY, _COUNTERS = 2, (3, 5)


def _primes() -> Iterator[int]:
    value = 7
    while True:
        if all(value % factor for factor in range(2, isqrt(value) + 1)):
            yield value
        value += 2


def _move(turn: int, old: int, new: int) -> list[str]:
    return [f"{turn}/{new}", f"{turn}/{old}"]


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program, a list that each step goes down and up once.

    ``move(x, y)`` turns ``x`` into ``y`` on the way down, as often as it can, if
    ``y`` is not there yet.  On the way up it does nothing, as ``turn`` is not there.
    """
    machine = machine[:-REPORTING]
    halt = len(machine)
    primes = _primes()
    turn, rest, first = next(primes), next(primes), next(primes)
    down = [next(primes) for _ in range(halt + 1)]
    up = [next(primes) for _ in range(halt)]

    move = partial(_move, turn)

    # Going down a state becomes the edge that the machine takes from it.
    step: list[str] = []
    into: list[list[int]] = [[] for _ in range(halt + 1)]
    into[0].append(first)
    for state, (op, arg, *to) in enumerate(machine):
        counter = _COUNTERS[arg]
        edges = [next(primes) for _ in to]
        for edge, target in zip(edges, to, strict=True):
            into[target].append(edge)
        if op == "inc":
            step += move(down[state], edges[0] * counter)
        else:
            step += move(down[state] * counter, edges[0])
            step += move(down[state], edges[1])
    # Then the edge becomes a state, and its rank goes to the history's end.  This
    # list takes it from there, so from the bottom up it puts it there.
    base = max(map(len, into))
    undo = move(_HISTORY**base, rest)
    for rank in reversed(range(base)):
        for state, edges in enumerate(into):
            if rank < len(edges):
                undo += move(down[state] * _HISTORY**rank, edges[rank])
    undo += move(rest, _HISTORY)
    # Both ends of the list turn back unless the machine halts.
    ends = [f"{one}/{other}" for one, other in zip(up, down, strict=False)]
    value = first * prod(map(pow, _COUNTERS, start))
    return " ".join([str(value), *ends, *step, *reversed(undo), *ends])


def _run(code: str) -> str:
    value = dump_integer(native_runner(run)(code))
    powers = []
    for prime in _COUNTERS:
        powers.append(0)
        while value % prime == 0:
            value //= prime
            powers[-1] += 1
    return "1" * powers[0] + "0" + "1" * powers[1]


def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, _run, count=15, printing=False)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("REFRACTRAN", compile_machine)


@pytest.mark.parametrize("size", range(1, 6))
def test_bits_need_no_history(size: int) -> None:
    """Count up until all bits are 0 again: docs/proofs/efficiency.md.

    The ways into ``down[i]``, from a bit that is now 1 and from the next one's, are
    told apart by the bit.
    """
    primes = _primes()
    turn, first = next(primes), next(primes)
    move = partial(_move, turn)
    bits, up, down = ([next(primes) for _ in range(size)] for _ in range(3))
    up.append(next(primes))
    step: list[str] = []
    undo: list[str] = []
    into = first
    for at in reversed(range(size)):
        carry, stop, later = next(primes), next(primes), next(primes)
        step += move(up[at] * bits[at], carry) + move(up[at], stop * bits[at])
        step += move(down[at], later)
        undo += move(up[at + 1], carry)
        undo += move(down[at] * bits[at], stop * bits[at]) + move(down[at], into)
        into = later
    undo += move(up[0], into)
    ends = [f"{next(primes)}/{state}" for state in (*up[:-1], *down)]
    code = " ".join([str(first), *ends, *step, *reversed(undo), *ends])
    result = Language("REFRACTRAN").run(
        code, limits=ExecutionLimits(max_steps=130 * size * 2**size)
    )
    assert result.error is None
    assert dump_integer(result.observation.output) == up[-1]
    if size > 2:
        short = Language("REFRACTRAN").run(
            code, limits=ExecutionLimits(max_steps=40 * size * 2**size)
        )
        assert isinstance(short.error, ExecutionBudgetError)
