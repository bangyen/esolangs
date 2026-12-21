"""Turing machines in Lorry: docs/proofs/lorry-turing.md."""

from __future__ import annotations

import random

import pytest

from esolangs import ExecutionBudgetError, ExecutionLimits, Language
from esolangs.languages.lorry.interpreter import run
from tests.interpreters.runner import native_runner

#: What to write, where to move and the next state, by state and by the bit read.
type _Rules = list[tuple[tuple[int, int, int], tuple[int, int, int]]]

#: The depots near home: the fuel of a round, a copy, its stages and a copy.
_FUEL, _SPARE, _STAGES, _DONE = 1, 2, 3, 4
#: A block's cells, after its store and its fuel: the bit, the mark, two flags
#: and two flags for each state.
_BIT, _MARK, _FLAG, _RUN, _STATES = 1, 2, 3, 4, 5


def _fuel(code: str) -> int:
    """Return the most that code without rounds takes from its block."""
    return code.count("-")


# Each of these starts and ends with no fuel in the tank, at a block's fuel.


def _set(cell: int) -> str:
    return "-" * (2 * cell + 1) + ">" * cell + "+" + "<" * cell


def _clear(cell: int) -> str:
    return "-" * (2 * cell - 1) + ">" * cell + "-" + "<" * cell


def _take(cell: int) -> str:
    """Clear a flag, and end with 1 in the tank if it was set."""
    return "-" * (2 * cell) + ">" * cell + "-" + "<" * cell


def _when(cell: int, code: str) -> str:
    """Clear a flag, and run the code if it was set."""
    return f"{_take(cell)}[{code}]"


def _if(cell: int, code: str) -> str:
    return _when(cell, _set(cell) + code)


def _while(cell: int, code: str) -> str:
    return f"{_take(cell)}[{code}{_take(cell)}]"


def _has(amount: int) -> str:
    """End with 1 in the tank if this much is here, and all else here."""
    return "-" * amount + "+" * (amount - 1)


# Each of these starts and ends with no fuel in the tank, at home.


def _add(depot: int, count: int = 1) -> str:
    return "-" * (2 * depot + count) + ">" * depot + "+" * count + "<" * depot


def compile_machine(rules: _Rules) -> tuple[str, int, int]:
    """Return the program, how long a block is and where the first one's fuel is."""
    size = len(rules)
    block = _STATES + 2 * size + 1
    first = 2 * block
    store = first - 1

    home = "-" * (block + 1) + "[" + "-" * (block + 1) + "<" * block + "]"
    enter = "".join(
        _when(_STATES + size + state, _set(_STATES + state) + _set(_RUN))
        for state in range(size)
    )
    unmarked = _set(_FLAG) + _if(_MARK, _clear(_FLAG))
    tests = 3 * (_fuel(unmarked + _take(_FLAG)))
    # What is brought along to a block, for all until its fuel is known to do.
    bring = _fuel(enter + _take(_RUN) * 2 + _set(_MARK) + home) + tests
    leave = 2 * bring + 5 * block + tests
    drop = leave + 4 * block
    load = 3 * (drop + block + 1)
    chunk = leave + load + 3

    def right(code: str = "") -> str:
        return "-" * (block + bring) + ">" * block + "+" * bring + code

    out = "-" * (first + bring) + ">" * first + "+" * bring
    pack = "-" * (load + 2) + "<" + "+" * load + ">"
    packs = (
        f"{out}{_has(leave)}[{_has(chunk)}[{pack}{_has(chunk)}]"
        f"{right()}{_has(leave)}]{home}"
    )
    sweep = (
        f"{'-' * (store + drop + 2)}{'>' * store}"
        f"[{'-' * load}>{'+' * drop}{'>' * (block - 1)}]"
    )
    stage = packs + _while(store, _add(store) + sweep + home)
    haul = (
        _while(_FUEL, _add(_SPARE, 8))
        + _while(_SPARE, _add(_FUEL) + _add(store, load))
        + _add(_STAGES)
        + _while(_STAGES, _add(_DONE) + stage)
        + _while(_DONE, _add(_STAGES))
    )

    def act(bit: int, rule: tuple[int, int, int]) -> str:
        new, move, state = rule
        write = "" if new == bit else _set(_BIT) if new else _clear(_BIT)
        go = right() if move > 0 else "-" * block + "<" * block
        return write + go + (_set(_STATES + size + state) if state < size else "")

    # The mark is free here, so it says that the bit is 1.
    step = "".join(
        _when(
            _STATES + state,
            _set(_FLAG)
            + _if(_BIT, _clear(_FLAG) + _set(_MARK))
            + _when(_FLAG, act(0, zero))
            + _when(_MARK, act(1, one)),
        )
        for state, (zero, one) in enumerate(rules)
    )
    low = _set(_FLAG) + _has(_fuel(step) + leave + tests) + f"[{_clear(_FLAG)}]"
    on = f"{_has(leave)}[{unmarked}]"
    refuel = (
        _set(_MARK)
        + _set(_FLAG)
        + _while(_FLAG, home + haul + out + on + _while(_FLAG, right(on)) + unmarked)
        + _clear(_MARK)
    )
    cycle = low + _while(_FLAG, refuel + low) + step + enter
    begin = _add(_FUEL) + out + _set(_STATES) + _set(_RUN)
    return begin + _while(_RUN, cycle), block, first


def _simulate(rules: _Rules, cap: int) -> tuple[list[int], int] | None:
    """Return the tape and the steps, or None at the cap or left of the start."""
    tape, at, state = [0], 0, 0
    for steps in range(cap):
        if state == len(rules):
            return tape, steps
        tape[at], move, state = rules[state][tape[at]]
        at += move
        if at < 0:
            return None
        tape += [0] * (at == len(tape))
    return None


def _random(count: int, states: int, least: int) -> list[_Rules]:
    """Return machines that halt after ``least`` steps or more."""
    rng = random.Random(0)
    found: list[_Rules] = []

    def rule() -> tuple[int, int, int]:
        return rng.randrange(2), rng.choice((1, -1)), rng.randrange(states + 1)

    while len(found) < count:
        rules = [(rule(), rule()) for _ in range(states)]
        ran = _simulate(rules, 200)
        if ran and ran[1] >= least and any(ran[0]):
            found.append(rules)
    return found


@pytest.mark.medium
def test_compiled_turing_machines_agree_with_a_simulator() -> None:
    caught = 0
    # The last one goes out further than one round brings fuel.
    there = [(bit, 1, at + 1) for at, bit in enumerate((1, 0, 1, 1, 0, 0, 1, 1))]
    again = [(at % 2, -1, 9 + at) for at in range(4)]
    chain = [(rule, rule) for rule in [*there, *again]]
    machines = [*_random(12, 2, 5), *_random(12, 3, 8), chain]
    for rules in machines:
        code, block, first = compile_machine(rules)
        depots = [0, *map(int, native_runner(run)(code).split())]
        ran = _simulate(rules, 200)
        assert ran
        tape = ran[0]
        bits = depots[first + _BIT :: block]
        assert (bits + [0] * len(tape))[: len(tape)] == tape, rules
        assert not any(bits[len(tape) :])
        # Nothing but fuel is left over.
        assert all(
            not any(depots[at::block]) for at in range(first + 2, first + block - 1)
        )
        other: _Rules = [((1 - a, *b), (1 - c, *d)) for (a, *b), (c, *d) in rules]  # type: ignore[misc]
        caught += _simulate(other, 200) != ran
    assert caught == len(machines)


def test_a_machine_that_never_halts_runs_forever() -> None:
    code, *_ = compile_machine([((1, 1, 0), (1, 1, 0))])
    result = Language("Lorry").run(code, limits=ExecutionLimits(max_steps=20_000))
    assert isinstance(result.error, ExecutionBudgetError)
