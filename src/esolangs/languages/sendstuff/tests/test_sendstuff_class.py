"""Two-counter machines in SendStuff: docs/proofs/turing-completeness.md."""

from __future__ import annotations

import sys
from collections import defaultdict
from collections.abc import Iterator

import pytest

from esolangs.languages.sendstuff.interpreter import _Machine, run
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_endless, check_short


@pytest.fixture(autouse=True)
def _long_integers() -> Iterator[None]:
    """Let the factors be written out: they pass Python's 4,300 digits."""
    limit = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    yield
    sys.set_int_max_str_digits(limit)


#: A cell's bits: two ones that mark its start, then tracks on odd places, so
#: that no other two ones are ever adjacent.
_LIVE, _MARK, _ORIGIN, _COUNT, _HEADS = 0, 1, 3, (5, 7), 9

#: A term is a product of bits, each a place counted from its cell's start.
type _Term = tuple[int, ...]


def _power(least: int) -> int:
    """Return the first power of 2 that is at least ``least``."""
    return 1 << (least - 1).bit_length()


def _rule(machine: Machine, wide: int) -> dict[_Term, set[int]]:
    """Return the places each product of a live cell's bits is added to, mod 2."""
    rule: dict[_Term, set[int]] = defaultdict(set)

    def add(term: _Term, *places: int) -> None:
        rule[term] ^= set(places)

    def go(state: int) -> int:
        return _HEADS + 4 * state

    def back(state: int) -> int:
        return _HEADS + 4 * state + 2

    cell, end = (_LIVE, _MARK), go(len(machine))
    add((), *cell)
    for place in (_ORIGIN, *_COUNT):
        add((place,), place)
        add((end, place), place)
    # The halted head moves right and clears every cell it leaves.
    add((end,), *cell)
    add((end, wide), end + wide)
    for state, (op, arg, *to) in enumerate(machine):
        head, home = go(state), back(to[0])
        if op == "out":
            add((head,), go(to[0]))
            continue
        mark = _COUNT[arg]
        if op == "inc":
            # Walk right to the first unmarked cell, starting it if need be.
            add((head,), mark, home)
            add((head, mark), mark, home, head + wide, wide, wide + 1)
            add((head, mark, wide), wide, wide + 1)
        else:
            # Walk right to the last marked cell; at once to[1] if there is none.
            add((head,), go(to[1]))
            add((head, mark), go(to[1]), mark, home)
            add((head, mark, mark + wide), mark, home, head + wide)
    for state in range(len(machine) + 1):
        # Walk left to the origin.
        add((back(state),), back(state) - wide)
        add((back(state), _ORIGIN), back(state) - wide, go(state))
    return {(*cell, *term): places for term, places in rule.items() if places}


def _pick(place: int, size: int) -> list[str]:
    """Return the halvings that keep the bits at ``place`` modulo ``size``."""
    bits = size.bit_length() - 1
    return [("RightHalf", "LeftHalf")[place >> i & 1] for i in range(bits)]


def _step(machine: Machine, wide: int) -> list[str]:
    """Return the chain of commands that applies the rule to every cell."""
    rule = _rule(machine, wide)
    lanes = _power(len(rule))
    top = _power(max(map(len, rule))).bit_length() - 1
    room = _power(top + 1)
    # Lane r of bit q is the sum of term r's bits, weighted to total 2^top: its
    # top bit is their product.
    gap, products = room * lanes, 0
    for lane, term in enumerate(rule):
        weights = [1] * (len(term) - 1) + [2**top - len(term) + 1]
        for place, weight in zip(term, weights, strict=True):
            products += weight << gap * (2 * wide - place) + room * lane
    # Each lane is sent to its places, where the low bit of the sum is kept.
    space = _power(sum(map(len, rule.values())).bit_length())
    sums = 0
    for lane, places in enumerate(rule.values()):
        for place in places:
            sums += 1 << space * (lanes * (wide + place) - lane)
    return [
        *["Interleave"] * (gap.bit_length() - 1),
        f"Multiply {products}",
        *_pick(top, room),
        *["Interleave"] * (space.bit_length() - 1),
        f"Multiply {sums}",
        *_pick(0, space * lanes),
        f"DivideBy {1 << 3 * wide}",
    ]


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the program: one loop, each turn of it one step of the rule."""
    wide = _power(_HEADS + 4 * (len(machine) + 1) + 2)
    cells = 1 << _ORIGIN | 1 << _HEADS
    for cell in range(max(*start, 1)):
        marks = [
            _LIVE,
            _MARK,
            *(p for p, n in zip(_COUNT, start, strict=True) if cell < n),
        ]
        cells += sum(1 << place for place in marks) << cell * wide
    prints = [
        "".join(
            f">({step} " for step in [*_pick(_HEADS + 4 * state, wide), "Subtract 1"]
        )
        + f">(Constant {48 + arg} >(Output"
        + ")" * (wide.bit_length() + 2)
        for state, (op, arg, *_) in enumerate(machine)
        if op == "out"
    ]
    step = _step(machine, wide)
    chain = " ".join(f">({command}" for command in step)
    body = " ".join([*prints, chain, ">loop" + ")" * len(step)])
    return f">(Add {cells} >loop(Subtract 1 >(Add 1 {body})))"


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_short(compile_machine, native_runner(run), count=6)


@pytest.mark.medium
def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("SendStuff", compile_machine, steps=400)


@pytest.mark.medium
def test_two_sends_wait_at_most() -> None:
    """Only the one number grows: the sends left waiting stay at two."""
    deepest = []

    def measured(program: str) -> str:
        machine = _Machine(program, ScriptedIO(""))
        while not machine.halted:
            deepest.append(len(machine.stack))
            machine.step()
        return native_runner(run)(program)

    check_short(compile_machine, measured, count=6)
    assert max(deepest) == 2
