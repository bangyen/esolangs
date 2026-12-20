"""Halting in Decleq is decidable: docs/proofs/weaker-classes.md."""

from __future__ import annotations

import random

import pytest

from esolangs.exceptions import HaltError
from esolangs.languages.decleq.interpreter import _advance, _Machine, _operands
from esolangs.runtime.io import ScriptedIO
from tests.support.ring_machine import Ring, cases, endless


def _halts(memory: tuple[int, ...]) -> bool:
    """Decide a program that reads no input, by the first state that repeats.

    A write stores one less than a value that was there, so no value is ever
    more than the greatest of the source.  One far below zero is as good as any
    other: no such cell exists.
    """
    floor = -max(len(memory), *memory) - 4
    state = 0, memory
    seen = set()
    while 0 <= state[0] < len(state[1]):
        if state in seen:
            return False
        seen.add(state)
        if _operands(state)[0] == -1:
            return True
        try:
            counter, cells = _advance(state)
        except HaltError:
            return True
        state = counter, tuple(max(cell, floor) for cell in cells)
    return True


def _runs(memory: tuple[int, ...], steps: int) -> bool:
    """Return whether the program is still running after some steps."""
    state = 0, memory
    for _ in range(steps):
        if not 0 <= state[0] < len(state[1]) or _operands(state)[0] == -1:
            return False
        try:
            state = _advance(state)
        except HaltError:
            return False
    return True


@pytest.mark.medium
def test_every_program_halts_or_repeats() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(3000):
        size = rng.choice((6, 9, 12))
        memory = tuple(
            rng.randrange(0, size, 3) if k % 3 == 2 else rng.randint(-1, size + 2)
            for k in range(size)
        )
        halts = _halts(memory)
        count[halts] += 1
        # Nothing here takes longer to halt than this.
        assert halts != _runs(memory, 500), memory
    assert min(count) > 100, count


def compile_ring(ring: Ring, size: int) -> tuple[str, int]:
    """Return a program, and the address before the ring, which is at its end.

    Only the numbers depend on ``size``.  Each state reads and writes by instructions
    of its own, whose addresses all go down by 1 in each step.
    """
    code: list[int | str] = []
    labels: dict[str, int] = {}

    def emit(source: int | str, into: int | str, to: int | str = "") -> None:
        code.extend((source, into, to or f"#{len(code) + 3}"))

    pointers = [
        f"{kind} {state}" for state in range(len(ring)) for kind in ("read", "0", "1")
    ]
    emit("nil", "spare", "reset")
    for state, branches in enumerate(ring):
        labels[f"state {state}"] = len(code)
        labels[f"read {state}"] = len(code)
        emit(0, "spare", f"on 0 {state}")
        # A 1 is a 2 in the cell, and what was never written is a 0.
        for bit in (1, 0):
            write, to = branches[bit]
            labels[f"on {bit} {state}"] = len(code)
            labels[f"{bit} {state}"] = len(code) + 1
            emit("three" if write else "one", 0)
            for pointer in pointers:
                emit(pointer, pointer)
            go = "end" if to == len(ring) else f"state {to}"
            emit("left", "left", f"around {bit} {state}")
            emit("nil", "spare", go)
            labels[f"around {bit} {state}"] = len(code)
            for pointer in pointers:
                emit("top", pointer)
            emit("size", "left")
            emit("nil", "spare", go)
    labels["reset"] = len(code)
    for pointer in pointers:
        emit("top", pointer)
    emit("size", "left")
    emit("nil", "spare", "state 0")
    data = ["nil", "spare", "one", "three", "left", "top", "size"]
    labels |= {name: len(code) + k for k, name in enumerate(data)}
    low = len(code) + len(data) - 1
    labels["end"] = low + size + 1
    code += [0, 0, 1, 3, 0, low + size + 1, size + 1]
    return (
        " ".join(
            str(
                cell
                if isinstance(cell, int)
                else int(cell[1:])
                if cell[0] == "#"
                else labels[cell]
            )
            for cell in code
        ),
        low,
    )


@pytest.mark.parametrize(("size", "least"), [(1, 1), (4, 8), (300, 3)])
def test_every_ring_machine_compiles(size: int, least: int) -> None:
    for ring, cells in cases(size, 20, least=least, cap=80):
        code, low = compile_ring(ring, size)
        machine = _Machine(code, ScriptedIO(""))
        while not machine.halted:
            machine.step()
        memory = [*machine.memory, *[0] * size]
        assert [memory[low + size - k] // 2 for k in range(size)] == cells, ring


def test_an_endless_ring_machine_runs_on() -> None:
    machine = _Machine(compile_ring(endless(5), 5)[0], ScriptedIO(""))
    for _ in range(20_000):
        machine.step()
    assert not machine.halted


def test_a_long_ring_takes_a_short_program() -> None:
    ring = endless(3)
    assert len(compile_ring(ring, 10**30)[0]) < 5 * len(compile_ring(ring, 1)[0])
