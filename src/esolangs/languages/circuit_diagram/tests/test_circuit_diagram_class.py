"""Halting ignores the input and is quick: docs/proofs/circuit-diagram-halting.md."""

from __future__ import annotations

import random
from itertools import product
from typing import Literal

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


#: An operation on widths, by the values before it: ``("in", name)``,
#: ``("const", w)``, ``("add", i, j)``, ``("sub", i, j)`` for the ith less the jth,
#: ``("lo", i)`` and ``("hi", i)`` for half of it, rounded down or up,
#: ``("call", name, i)`` and ``("out", i)``.
type _Op = tuple[str] | tuple[str, int | str] | tuple[str, int | str, int]


def _lay(ops: list[_Op]) -> list[str]:
    """Return rows that compute ``ops`` on widths and print the last.

    Each value has a row, and gates lie below them, as in ``compile_circuit``.  A
    call puts the input's width in place of its name, which moves the rest of
    the line, so an input has a line of its own that ends in dots over its row.
    """
    values = [k for k, op in enumerate(ops) if op[0] != "out"]
    top = int(ops[0][0] == "in")
    row = {k: 2 * n + top for n, k in enumerate(values)}
    gates = [k for k, op in enumerate(ops) if op[0] not in ("in", "const")]
    bottom = 2 * len(values) + 2 + top
    cells: dict[tuple[int, int], str] = {}
    taps: dict[int, list[int]] = {k: [] for k in values}

    def wire(k: object, col: int, end: int) -> None:
        assert isinstance(k, int)
        taps[k].append(col)
        cells.update({(r, col): "|" for r in range(row[k] + 1, end)})

    for n, k in enumerate(gates):
        kind, *args = ops[k]
        g = 10 * n + 14
        if kind == "call":
            name, *args = args
        else:
            name = {"add": ">", "sub": "%", "lo": "<", "hi": "<", "out": ":"}[kind]
        wire(args[0], g - 4, bottom)
        cells |= {(bottom, g - 4): ".", (bottom, g): str(name)}
        cells |= {(bottom, g - back): "-" for back in (3, 2, 1)}
        if len(args) == 2:
            wire(args[1], g - 2, bottom - 2)
            cells |= {(bottom - 2, g - 2): ".", (bottom - 1, g - 1): "\\"}
        if kind in ("lo", "hi"):
            # Both halves come out on the diagonals.
            cells |= {(bottom - 1, g + 1): ".", (bottom + 1, g + 1): "."}
            if kind == "lo":
                wire(k, g + 1, bottom - 1)
            else:
                cells |= {(bottom + 1, g + 2): "-", (bottom + 1, g + 3): "."}
                wire(k, g + 3, bottom + 1)
        elif kind != "out":
            cells |= {(bottom, g + 1): "-", (bottom, g + 2): "."}
            wire(k, g + 2, bottom)
    for k in values:
        if not taps[k]:
            continue
        start = min(taps[k])
        if ops[k][0] == "in":
            cells |= {(0, c): char for c, char in enumerate(f"-{ops[k][-1]}-......")}
            cells[row[k], 6] = "."
            start = 7
        elif ops[k][0] == "const":
            head = f"(-{ops[k][-1]}-"
            cells |= {(row[k], c): char for c, char in enumerate(head)}
            start = len(head)
        for col in range(start, max(taps[k]) + 1):
            place = row[k], col
            cells[place] = "." if col in taps[k] else "=" if place in cells else "-"
    return [
        "".join(cells.get((r, c), " ") for c in range(10 * len(gates) + 15)).rstrip()
        for r in range(bottom + 2)
    ]


type _Clause = list[tuple[int, bool]]


def compile_qbf(quantifiers: str, clauses: list[_Clause]) -> list[str]:
    """Return a diagram that is a program iff the formula is true, and then runs
    forever.

    ``quantifiers`` has ``A`` or ``E`` for each variable, and each clause is of
    literals, a variable and whether it is positive.  A function for each
    variable calls the next one at two widths, for it 0 and 1.  The last
    takes the bits of the width and returns the formula, 3 for true and 2 for
    false, as ``(u + v) / 2`` rounded down is AND and rounded up is OR.
    """
    count = len(quantifiers)
    names = "bcdefghjkm"
    ops: list[_Op] = [("in", "n"), ("const", 2), ("const", 5)]

    def put(op: _Op) -> int:
        ops.append(op)
        return len(ops) - 1

    bits, rest = [], 0
    for _ in range(count):
        half = put(("lo", rest))
        bits.append(put(("sub", put(("add", rest, 1)), put(("add", half, half)))))
        rest = half

    def fold(values: list[int], kind: Literal["lo", "hi"]) -> int:
        out = values[0]
        for other in values[1:]:
            out = put((kind, put(("add", out, other))))
        return out

    literals = [
        [bits[var] if positive else put(("sub", 2, bits[var])) for var, positive in c]
        for c in clauses
    ]
    ops.append(("out", fold([fold(c, "hi") for c in literals], "lo")))
    rows = ["{" + names[count], *_lay(ops), "}"]
    for var in reversed(range(count)):
        then = names[var + 1]
        kind = "lo" if quantifiers[var] == "A" else "hi"
        ops = [("in", "n"), ("const", 2**var), ("call", then, 0), ("add", 0, 1)]
        ops += [("call", then, 3), ("add", 2, 4), (kind, 5), ("out", 6)]
        rows += ["{" + names[var], *_lay(ops), "}"]
    # The width is 2^count with the bits below, and the end takes 2 off.  A
    # flip-flop below runs forever.
    ops = [("const", 2**count), ("const", 2), ("call", names[0], 0), ("sub", 2, 1)]
    return rows + _lay([*ops, ("out", 3)]) + grid("circuit_diagram", "flip_flop.txt")


def _true(
    quantifiers: str, clauses: list[_Clause], bits: tuple[bool, ...] = ()
) -> bool:
    if len(bits) == len(quantifiers):
        return all(any(bits[var] == positive for var, positive in c) for c in clauses)
    both = [_true(quantifiers, clauses, (*bits, bit)) for bit in (False, True)]
    return all(both) if quantifiers[len(bits)] == "A" else any(both)


def _is_program(rows: list[str]) -> bool:
    try:
        _Machine(rows, ScriptedIO(""))
    except ValueError:
        return False
    return True


def test_whether_it_is_a_program_is_a_formula() -> None:
    """The control is the formula with each quantifier the other way."""
    rng = random.Random(1)
    count = [0, 0]
    caught = 0
    for _ in range(40):
        quantifiers = "".join(rng.choice("AE") for _ in range(rng.randint(1, 3)))
        clauses = [
            [(rng.randrange(len(quantifiers)), rng.random() < 0.5) for _ in range(3)]
            for _ in range(rng.randint(1, 3))
        ]
        rows = compile_qbf(quantifiers, clauses)
        true = _true(quantifiers, clauses)
        assert _is_program(rows) == true, (quantifiers, clauses)
        assert not true or not _halts(rows)
        other = quantifiers.translate(str.maketrans("AE", "EA"))
        caught += _true(other, clauses) != true
        count[true] += 1
    assert min(count) > 10, count
    assert caught > 5, caught
