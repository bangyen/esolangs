"""Halting ignores the input: docs/proofs/circuit-diagram-halting.md."""

from __future__ import annotations

import random
from itertools import product

from esolangs.languages.circuit_diagram.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.fixtures import grid

type _Presence = tuple[tuple[bool, ...], tuple[tuple[bool, ...], ...]]


def _follow(
    rows: list[str], bits: tuple[int, ...]
) -> tuple[list[_Presence], list[object]]:
    """Return what carried a value each generation, and the values, to a repeat."""
    machine = _Machine(rows, ScriptedIO("\n".join(map(str, bits))))
    presence: list[_Presence] = []
    values: list[object] = []
    while not machine.halted:
        now = (
            tuple(value is not None for value in machine.values),
            tuple(tuple(s is not None for s in slots) for slots in machine.latches),
        )
        if now in presence:
            break
        presence.append(now)
        values.append(machine.values)
        machine.step()
    return presence, values


def test_what_fires_when_does_not_depend_on_the_input() -> None:
    """The control is that the values themselves do depend on it."""
    rng = random.Random(0)
    seeds = [
        grid("circuit_diagram", "flip_flop.txt"),
        grid("circuit_diagram", "constant.txt"),
        ["-.", "  x.~.-:", "-."],
    ]
    ran = moved = 0
    for _ in range(2500):
        rows = rng.choice(seeds)
        width = max(map(len, rows))
        cells = [list(row.ljust(width)) for row in rows]
        for _ in range(rng.randint(0, 4)):
            rng.choice(cells)[rng.randrange(width)] = rng.choice(" .-=/\\|~aoxAOX:")
        rows = ["".join(row).rstrip() for row in cells]
        inputs = sum(row.lstrip().startswith("-") for row in rows)
        try:
            runs = [_follow(rows, bits) for bits in product((0, 1), repeat=inputs)]
        except ValueError:  # not a circuit
            continue
        ran += 1
        assert all(presence == runs[0][0] for presence, _ in runs), rows
        moved += any(values != runs[0][1] for _, values in runs)
    assert ran > 100
    assert moved > 100
