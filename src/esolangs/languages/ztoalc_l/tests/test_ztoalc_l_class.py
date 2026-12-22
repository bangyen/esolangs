"""A universal two-counter machine in ZTOALC L: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import random
from functools import cache

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.ztoalc_l.interpreter import _Machine, _prepare_source
from esolangs.runtime.io import ScriptedIO
from tests.support.counter_machine import DOUBLE, SPIN, Machine, _random

#: One pass a step, on the cycle 2 3 10 5 16 8 4 of the Collatz walk.  2 ends
#: the run at state 0; 10 tests the counter, whose nonzero way 11 rejoins at 16
#: through ``jump if 1`` at 20; ``f`` says which way was taken.
_MAIN = {
    2: "jump if s",
    3: "c = C[s]",
    10: "jump if N[c]",
    5: "f = 0",
    11: "f = 1",
    20: "jump if 1",
    16: "N[c] += U[f][s]",
    8: "N[c] -= V[f][s]",
    4: "s = X[f][s]",
    6: "s = 1",
} | dict.fromkeys((34, 17, 52, 26, 13, 40, 21, 64, 32), "")
#: A state's record: its counter, then what to add, take off and go to on 0 and
#: on a positive counter.
_READ = [
    "C[i] = input",
    *(f"{t}[{f}][i] = input" for f in (0, 1) for t in "UVX"),
    "i += 1",
    "r -= 1",
]
_INIT = [
    "m = input",
    "t = m",
    "t += 1",
    "C = [t]",
    *(line for t in "UVX" for line in (f"{t} = [2]", f"{t}[0] = [t]", f"{t}[1] = [t]")),
    "N = [3]",
    "N[1] = input",
    "N[2] = input",
    "i = 1",
    "r = m",
]


def _ladder(start: int, rungs: int, halvings: int, slots: list[str]) -> dict[int, str]:
    """Place ``slots`` from odd ``start`` up rungs, a corridor, and down halvings.

    An odd slot p goes to 3p + 1, whose ``jump if 1`` steps to 3p + 2, odd again.
    After the last rung jumps climb to a multiple of ``2**halvings``, and each
    line of the halving descent is a slot.
    """
    lines, at = {}, start
    texts = iter(slots)
    for _ in range(rungs):
        lines[at], lines[3 * at + 1] = next(texts), "jump if 1"
        at = 3 * at + 2
    lines[at] = next(texts)
    low = 3 * at + 1
    top = -(-low // 2**halvings) * 2**halvings
    lines |= dict.fromkeys(range(low, top), "jump if 1")
    for _ in range(halvings):
        lines[top], top = next(texts), top // 2
    assert next(texts, None) is None
    return lines


@cache
def program() -> str:
    """Return the program: read a machine, then run it.

    The read loop is the corridor 97..150 with its test at 99, and a body from
    151 that lands at 97; at r = 0, 99 climbs from 298 to 384 and halves to 6.
    The start, 545, lands at 98.
    """
    parts = [
        _MAIN,
        _ladder(151, 3, 7, [*_READ, "", ""]),
        dict.fromkeys(range(97, 151), "jump if 1") | {99: "jump if r"},
        dict.fromkeys(range(298, 384), "jump if 1"),
        {6 * 2**k: "" for k in range(1, 7)},
        _ladder(545, 5, 12, _INIT),
    ]
    lines: dict[int, str] = {}
    for part in parts:
        assert not lines.keys() & part.keys()
        lines |= part
    return "\n".join(["545", *(lines.get(k, "") for k in range(2, max(lines) + 1))])


def machine_input(machine: Machine, start: tuple[int, int]) -> str:
    """Return the machine as characters: states from 1, and 0 for the halt."""
    size = len(machine)
    codes = [size, *start]
    for op, counter, *to in machine:
        states = [0 if j >= size else j + 1 for j in to]
        if op == "inc":
            codes += [counter + 1, 1, 0, states[0], 1, 0, states[0]]
        else:
            codes += [counter + 1, 0, 0, states[1], 0, 1, states[0]]
    return "".join(map(chr, codes))


def _counters(machine: Machine, start: tuple[int, int], cap: int) -> tuple[int, ...]:
    a, state = list(start), 0
    for _ in range(cap):
        if state >= len(machine):
            return tuple(a)
        op, counter, *to = machine[state]
        taken = op == "dec" and not a[counter]
        if not taken:
            a[counter] += 1 if op == "inc" else -1
        state = to[taken]
    return ()


def _run(machine: Machine, start: tuple[int, int]) -> tuple[int, ...]:
    """Run to the halt; return counters 1 and 2."""
    run = _Machine(
        _prepare_source(program()), ScriptedIO(machine_input(machine, start))
    )
    for _ in range(10**7):
        if run.halted:
            counters = run.variables["N"]
            assert isinstance(counters, list)
            return tuple(int(str(counters[k])) for k in (1, 2))
        run.step()
    raise AssertionError("still running")


@pytest.mark.medium
def test_machines_agree_with_a_simulator() -> None:
    rng = random.Random(0)
    cases = [(DOUBLE, (12, 0)), *(_random(rng) for _ in range(300))]
    halted = moved = 0
    for machine, start in cases:
        if not (expected := _counters(machine, start, 300)):
            continue
        halted += 1
        assert _run(machine, start) == expected, (machine, start)
        moved += _counters(machine, (start[0] + 1, start[1]), 300) != expected
    assert halted > 100
    assert moved > 30


def test_a_machine_that_never_halts_runs_forever() -> None:
    result = Language("ZTOALC L").run(
        program(),
        stdin=machine_input(SPIN, (2, 0)),
        limits=ExecutionLimits(max_steps=200_000),
    )
    assert isinstance(result.error, ExecutionBudgetError), result
