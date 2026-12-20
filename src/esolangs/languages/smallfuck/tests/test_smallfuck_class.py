"""Halting in Smallfuck is PSPACE-complete: docs/proofs/halting-cost.md."""

from __future__ import annotations

import pytest

from esolangs.languages.smallfuck.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.ring_machine import Ring, cases, endless


def compile_ring(ring: Ring, size: int) -> str:
    """Return a program with the ring on its first cells.

    The loop has a part for each cell of the ring, which does one step.  So the place
    in the program is the place of the head.
    """
    states = len(ring)
    now, then = size, size + states
    run, one, zero = (then + states + 1 + k for k in range(3))
    code: list[str] = []
    at = 0

    def go(cell: int, text: str = "") -> None:
        nonlocal at
        code.append((">" if cell > at else "<") * abs(cell - at) + text)
        at = cell

    def act(cell: int, write: int, to: int) -> None:
        go(cell, "[*")
        if write:
            go(bit, "*")
        go(then + to, "*")
        go(cell, "]")

    go(now, "*")
    go(run, "*[")
    for bit in range(size):
        for state, (on_zero, on_one) in enumerate(ring):
            go(now + state, "[*")
            # Take the bit off and split on it.
            go(zero, "*")
            go(bit, "[*")
            go(one, "*")
            go(zero, "*")
            go(bit, "]")
            act(one, *on_one)
            act(zero, *on_zero)
            go(now + state, "]")
        for state in range(states + 1):
            go(then + state, "[*")
            go(now + state if state < states else run, "*")
            go(then + state, "]")
    go(run, "]")
    return "".join(code)


def _cells(machine: _Machine, size: int) -> list[int]:
    return list(machine.tape[:size])


@pytest.mark.parametrize("size", [1, 3, 5])
def test_every_ring_machine_compiles(size: int) -> None:
    for ring, cells in cases(size, 20, least=size, cap=60):
        machine = _Machine(compile_ring(ring, size), ScriptedIO(""))
        while not machine.halted:
            machine.step()
        assert _cells(machine, size) == cells, ring


def test_an_endless_ring_machine_runs_on() -> None:
    machine = _Machine(compile_ring(endless(3), 3), ScriptedIO(""))
    for _ in range(50_000):
        machine.step()
    assert not machine.halted
