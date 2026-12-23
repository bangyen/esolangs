"""Halting ignores the input and is quick: docs/proofs/circuit-diagram-halting.md."""

from __future__ import annotations

import random
from itertools import product
from typing import NamedTuple

import pytest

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
#: ``("half", i)`` for half of it, rounded down, ``("call", name, i, ...)`` with up to
#: three and ``("out", i)``.
type _Op = tuple[str | int, ...]


def _lay(ops: list[_Op]) -> list[str]:
    """Return rows that compute ``ops`` on widths and print the last.

    Each value has a row, and gates lie below them, as in ``compile_circuit``.  A
    call puts an input's width in place of its name, which moves the rest of the
    line, so the name is the last thing on it.
    """
    values = [k for k, op in enumerate(ops) if op[0] != "out"]
    row = {k: 2 * n for n, k in enumerate(values)}
    gates = [k for k, op in enumerate(ops) if op[0] not in ("in", "const")]
    bottom = 2 * len(values) + 2
    cells: dict[tuple[int, int], str] = {}
    taps: dict[int, list[int]] = {k: [] for k in values}

    def wire(k: str | int, col: int, end: int) -> None:
        assert isinstance(k, int)
        taps[k].append(col)
        cells.update({(r, col): "|" for r in range(row[k] + 1, end)})

    for n, k in enumerate(gates):
        kind, *args = ops[k]
        g = 12 * n + 16
        name: str | int
        if kind == "call":
            name, *args = args
            # From the top, a gate's inputs are the second, first and third here.
            args[:2] = reversed(args[:2])
        else:
            assert isinstance(kind, str)
            name = {"add": ">", "sub": "%", "half": "<", "out": ":"}[kind]
        wire(args[0], g - 4, bottom)
        cells |= {(bottom, g - 4): ".", (bottom, g): str(name)}
        cells |= {(bottom, g - back): "-" for back in (3, 2, 1)}
        if len(args) > 1:
            wire(args[1], g - 2, bottom - 2)
            cells |= {(bottom - 2, g - 2): ".", (bottom - 1, g - 1): "\\"}
        if len(args) > 2:
            wire(args[2], g - 6, bottom + 2)
            cells |= {(bottom + 2, g - 6 + c): char for c, char in enumerate(".---.")}
            cells[bottom + 1, g - 1] = "/"
        if kind == "half":
            # Both halves come out on the diagonals, and the upper is the smaller.
            cells |= {(bottom - 1, g + 1): ".", (bottom + 1, g + 1): "."}
            wire(k, g + 1, bottom - 1)
        elif kind != "out":
            cells |= {(bottom, g + 1): "-", (bottom, g + 2): "."}
            wire(k, g + 2, bottom)
    right = 12 * len(gates) + 16
    for k in values:
        start, end = min(taps[k], default=0), max(taps[k], default=-1)
        if ops[k][0] == "in":
            label = f"-{ops[k][1]}-"
            cells |= {(row[k], right + c): char for c, char in enumerate(label)}
            start, end = 0, right - 1
        elif ops[k][0] == "const":
            head = f"(-{ops[k][1]}-"
            cells |= {(row[k], c): char for c, char in enumerate(head)}
            start = len(head)
        for col in range(start, end + 1):
            place = row[k], col
            cells[place] = "." if col in taps[k] else "=" if place in cells else "-"
    return [
        "".join(cells.get((r, c), " ") for c in range(right + 3)).rstrip()
        for r in range(bottom + 3)
    ]


class _Sweeper(NamedTuple):
    """A machine whose head goes along a tape and back, a cell a step.

    ``table`` gives what to write and the next state, by the state and the symbol.
    """

    states: int
    symbols: int
    table: dict[tuple[int, int], tuple[int, int]]


def _sweep(machine: _Sweeper, tape: list[int], sweeps: int) -> int:
    """Return the state after that many sweeps from state 0."""
    state, tape = 0, list(tape)
    for _ in range(sweeps):
        for place, symbol in enumerate(tape):
            tape[place], state = machine.table[state, symbol]
        tape.reverse()
    return state


class _Body:
    """A function's operations on widths."""

    def __init__(self, *labels: str) -> None:
        self.ops: list[_Op] = [("in", label) for label in labels]

    def put(self, *op: str | int) -> int:
        self.ops.append(op)
        return len(self.ops) - 1

    def times(self, k: int, factor: int) -> int:
        """Return a value times at least 1, by doubling."""
        total = None
        while factor:
            if factor % 2:
                total = k if total is None else self.put("add", total, k)
            factor //= 2
            if factor:
                k = self.put("add", k, k)
        assert total is not None
        return total

    def halve(self, k: int, times: int) -> int:
        for _ in range(times):
            k = self.put("half", k)
        return k

    def look(self, place: int, offset: int, results: list[int]) -> int:
        """Return 1 more than ``results[place - offset]``.

        It is a sum of steps: ``(place - offset - at) / 2^h + 4``, rounded down, is 4
        from ``at`` on and 3 before.
        """
        high = len(results).bit_length()
        assert offset <= 2**high + 1
        rises: list[int] = []
        falls: list[int] = []
        for at in range(1, len(results)):
            change = results[at] - results[at - 1]
            if change:
                shift = self.put("const", 4 * 2**high - offset - at)
                step = self.halve(self.put("add", place, shift), high)
                (rises if change > 0 else falls).append(self.times(step, abs(change)))
        # The 3s add up to three times the last result less the first.
        spare = 3 * results[-1] + 1
        total = self.put("const", 1 + 4 * results[0] + 1)
        for step in rises:
            total = self.put("add", total, step)
        for step in falls:
            total = self.put("sub", total, step)
        return self.put("sub", total, self.put("const", spare))


def compile_sweeper(
    machine: _Sweeper, tape: list[int], end: int, length: int, sweeps: int
) -> list[str]:
    """Return a diagram that is a program iff ``machine`` ends in its last state, and
    then runs forever.

    It makes ``2^sweeps`` sweeps of ``2^length`` cells, the first of which are
    ``tape`` and the last ``end``.  Two widths hold a part of the tape each, with the
    nearest cell in the low bits and a 1 above all: the head takes a cell off one and
    puts it on the other.  The third is the state and 1.  Any number of steps is three
    functions of these, one for each.
    """
    names = iter("bcdefghjkmruvwyzBCDEFGHJKLMRSUVWYZ")
    bits = (machine.symbols - 1).bit_length()
    base = 2**bits
    rows: list[str] = []

    def define(body: _Body) -> str:
        name = next(names)
        result = len(body.ops) - 1
        rows.extend(["{" + name, *_lay([*body.ops, ("out", result)]), "}"])
        return name

    def look(which: int) -> _Body:
        """Return a body whose last value is 1 more than what the table gives."""
        body = _Body("n", "p", "q")
        taken = body.times(body.halve(0, bits), base)
        cell = body.put("sub", body.put("add", 0, body.put("const", 1)), taken)
        place = body.put("add", body.times(2, base), cell)
        results = [
            machine.table[state, symbol][which]
            for state, symbol in product(range(machine.states), range(base))
        ]
        body.look(place, base + 1, results)
        return body

    def twice(before: list[str]) -> list[str]:
        """Return the functions that do three functions two times."""
        after = []
        for last in before:
            body = _Body("n", "p", "q")
            middle = [body.put("call", name, 0, 1, 2) for name in before]
            body.put("call", last, *middle)
            after.append(define(body))
        return after

    take, put, turn = _Body("n", "p", "q"), look(0), look(1)
    take.halve(0, bits)
    # The symbol that is put has 1 too much.
    more = put.put("add", len(put.ops) - 1, put.times(1, base))
    put.put("sub", more, put.put("const", 1))
    step = [define(body) for body in (take, put, turn)]
    grow = _Body("n")
    grow.times(0, base)
    blank = define(grow)
    for _ in range(length):
        step = twice(step)
        grow = _Body("n")
        grow.put("call", blank, grow.put("call", blank, 0))
        blank = define(grow)
    # A sweep empties one part, and the next takes from the other.
    step[:2] = reversed(step[:2])
    for _ in range(sweeps):
        step = twice(step)

    main = _Body()
    one = main.put("const", 1)
    word = sum(symbol * base**place for place, symbol in enumerate(tape))
    first = main.put("call", blank, one)
    if end:
        far = main.times(main.halve(first, bits), end)
        first = main.put("add", first, far)
    first = main.put("add", first, main.put("const", word + 1))
    first = main.put("sub", first, one)
    state = main.put("call", step[2], first, one, one)
    state = main.put("sub", state, main.put("const", machine.states - 1))
    main.put("out", state)
    return [*rows, *_lay(main.ops), *grid("circuit_diagram", "flip_flop.txt")]


def _is_program(rows: list[str]) -> bool:
    try:
        _Machine(rows, ScriptedIO(""))
    except ValueError:
        return False
    return True


@pytest.mark.medium
def test_whether_it_is_a_program_is_how_a_sweeper_ends() -> None:
    """The control is the same machine with a tape that it cannot change."""
    rng = random.Random(1)
    count = [0, 0]
    caught = 0
    # States, symbols, and the logarithms of the cells and the sweeps.
    sizes = [(2, 2, 2, 1), (2, 2, 1, 2), (2, 2, 1, 1), (3, 2, 1, 1)]
    for states, symbols, length, sweeps in [*sizes * 6, (2, 4, 1, 1), (2, 2, 3, 3)]:
        reads = product(range(states), range(symbols))
        table = {at: (rng.randrange(symbols), rng.randrange(states)) for at in reads}
        machine = _Sweeper(states, symbols, table)
        *tape, end = [rng.randrange(symbols) for _ in range(rng.randint(1, 2**length))]
        rows = compile_sweeper(machine, tape, end, length, sweeps)
        full = [*tape, *[0] * (2**length - 1 - len(tape)), end]
        last = _sweep(machine, full, 2**sweeps) == states - 1
        assert _is_program(rows) == last, (machine, tape, end, length, sweeps)
        if last and length == 1 and not count[True]:
            assert not _halts(rows)
        stuck = {at: (at[1], to) for at, (_, to) in table.items()}
        other = _sweep(machine._replace(table=stuck), full, 2**sweeps)
        caught += (other == states - 1) != last
        count[last] += 1
    assert min(count) > 6, count
    assert caught > 3, caught
