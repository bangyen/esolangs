"""Halting ignores the input and is quick: docs/proofs/circuit-diagram-halting.md."""

from __future__ import annotations

import random
from itertools import product

from esolangs.languages.circuit_diagram.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.fixtures import grid
from tests.support.gate_circuit import Circuit, random_circuit, value
from tests.support.stack_machine import run_machine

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


def _halts(rows: list[str]) -> bool:
    machine = _Machine(rows, ScriptedIO(""))
    seen = set()
    while not machine.halted:
        state = machine.snapshot()
        if state in seen:
            return False
        seen.add(state)
        machine.step()
    return True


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
        machine = _Machine(rows, ScriptedIO(""))
        end = run_machine(machine, len(machine.wirings) + 2)
        assert end == ("halt" if _halts(rows) else "limit"), rows
        moved += any(values != runs[0][1] for _, values in runs)
    assert ran > 100
    assert moved > 100


def compile_circuit(circuit: Circuit) -> list[str]:
    """Return a diagram that halts iff the circuit's value is 0.

    A signal is 1 if its wiring ever has a value.  Each has a row, and gates lie
    below all rows with wires down from their inputs and up to their output.
    """
    last = len(circuit) + 1
    parts: list[tuple[tuple[int, ...], int]] = []
    for signal, (kind, one, other) in enumerate(circuit, 2):
        if kind == "and":
            parts.append(((one, other), signal))
        else:
            parts += [((one,), signal), ((other,), signal)]
    # A value on the last one goes around through one more.
    parts += [((last,), last + 1), ((last + 1,), last)]

    bottom = 2 * (last + 2) + 2
    taps: list[list[int]] = [[] for _ in range(last + 2)]
    cells: dict[tuple[int, int], str] = {}

    def down(signal: int, col: int, end: int) -> None:
        taps[signal].append(col)
        cells.update({(row, col): "|" for row in range(2 * signal + 1, end)})
        cells[end, col] = "."

    for k, (inputs, output) in enumerate(parts):
        gate = 8 * k + 6
        down(inputs[0], gate - 4, bottom)
        cells |= {(bottom, gate - back): "-" for back in (3, 2, 1)}
        if len(inputs) == 2:
            down(inputs[1], gate - 2, bottom - 2)
            cells[bottom - 1, gate - 1] = "\\"
        cells[bottom, gate] = "a" if len(inputs) == 2 else "~"
        cells[bottom, gate + 1] = "-"
        down(output, gate + 2, bottom)
    for signal, cols in enumerate(taps):
        for col in range(min(cols, default=0), max(cols, default=0) + 1):
            place = 2 * signal, col
            cells[place] = "." if col in cols else "=" if place in cells else "-"
    # Only the second signal has a source.
    if taps[1]:
        cells[2, min(taps[1]) - 1] = ")"
    return [
        "".join(
            cells.get((row, col), " ") for col in range(8 * len(parts) + 1)
        ).rstrip()
        for row in range(bottom + 1)
    ]


def test_it_evaluates_circuits() -> None:
    rng = random.Random(0)
    count = [0, 0]
    for _ in range(150):
        circuit = random_circuit(rng, rng.randint(2, 8))
        rows = compile_circuit(circuit)
        assert _halts(rows) == (not value(circuit)), circuit
        count[value(circuit)] += 1
    assert min(count) > 30, count
