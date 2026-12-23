"""Piet with two items on the stack: docs/proofs/fewest-resources.md."""

from __future__ import annotations

from esolangs.languages.piet.interpreter import _Machine, run
from esolangs.raster import Raster
from esolangs.runtime.codels import BLACK, COLOURS, WHITE
from esolangs.runtime.io import ScriptedIO
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_compiler,
    check_endless,
)

_STEPS = {
    "push": (0, 1),
    "pop": (0, 2),
    "+": (1, 0),
    "-": (1, 1),
    "*": (1, 2),
    "/": (2, 0),
    "dup": (4, 0),
    "pointer": (3, 1),
    "out": (5, 1),
}
_COLOURS = {steps: colour for colour, steps in COLOURS.items()}
_RIGHT, _DOWN, _UP = (1, 0), (0, 1), (0, -1)

Code = list[tuple[str, int]]


def _push(value: int) -> Code:
    return [("push", value)]


def _op(*names: str) -> Code:
    return [(name, 1) for name in names]


def _transform(prime: int) -> Code:
    """``n`` becomes ``m``, whose residue mod 4 is a turn of the pointer.

    For 2, ``m = 2n + 1``: 1 (down) iff 2 divides ``n``, else 3 (up).  For 3,
    ``m = floor(4n / 3) + 3 = 4q + r + 3`` with ``n = 3q + r``: up, right and
    down for r = 0, 1, 2.
    """
    if prime == 2:
        return [*_push(2), *_op("*"), *_push(1), *_op("+", "dup", "pointer")]
    return [
        *_push(4),
        *_op("*"),
        *_push(3),
        *_op("/"),
        *_push(3),
        *_op("+", "dup", "pointer"),
    ]


def _back(prime: int, residue: int) -> Code:
    """From ``m``, the new ``n``: taken down a step when ``prime`` divides it."""
    if prime == 2:
        return [*_push(1), *_op("-"), *_push(4 if residue == 0 else 2), *_op("/")]
    code = [*_push(3), *_op("-"), *_push(4), *_op("/")]
    if residue:
        code += [*_push(3), *_op("*"), *_push(residue), *_op("+")]
    return code


class _Canvas:
    def __init__(self) -> None:
        self.codels: dict[tuple[int, int], tuple[int, int, int]] = {}

    def code(
        self,
        at: tuple[int, int],
        way: tuple[int, int],
        colour: tuple[int, int],
        code: Code,
    ) -> tuple[tuple[int, int], tuple[int, int]]:
        """Lay blocks from ``at`` along ``way``; return the last one and its colour."""
        x, y = at
        for command, size in code:
            for _ in range(size):
                self.put((x, y), _COLOURS[colour])
                x, y = x + way[0], y + way[1]
            hue, light = _STEPS[command]
            colour = (colour[0] + hue) % 6, (colour[1] + light) % 3
        self.put((x, y), _COLOURS[colour])
        return (x, y), colour

    def white(self, start: tuple[int, int], end: tuple[int, int]) -> None:
        (x0, y0), (x1, y1) = start, end
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                self.put((x, y), WHITE)

    def put(self, at: tuple[int, int], colour: tuple[int, int, int]) -> None:
        assert (
            self.codels.get(at, colour) == colour or colour != WHITE == self.codels[at]
        ), at
        self.codels[at] = colour

    def raster(self) -> Raster:
        width = max(x for x, _ in self.codels) + 2
        height = max(y for _, y in self.codels) + 2
        rows: list[list[tuple[int, int, int]]] = [
            [BLACK] * width for _ in range(height)
        ]
        for (x, y), colour in self.codels.items():
            rows[y][x] = colour
        return Raster(tuple(map(tuple, rows)))


def compile_machine(machine: Machine, start: tuple[int, int]) -> Raster:
    """Return a picture that runs ``machine`` with at most two values stacked.

    State ``s`` is a row entered from the left.  Each exit runs east on a track
    of its own to its target's column, turns south where black stops it, west
    at the bottom, north up the target's column at the left and east into the
    row: white turns clockwise when blocked, and goes straight across white.
    """
    machine = machine[:-REPORTING]
    size = len(machine)
    rows = [80 + 120 * s for s in range(size + 1)]
    lanes = [3 + 2 * j for j in range(size + 1)]
    left = lanes[-1] + 3
    canvas = _Canvas()
    #: Each exit: where its track starts, and the state it goes to.
    exits: list[tuple[tuple[int, int], int]] = []

    init: Code = _push(1)
    for counter, count in enumerate(start):
        init += [*_push(2 + counter), *_op("*")] * count
    end, _ = canvas.code((0, 0), _RIGHT, (0, 0), init)
    exits.append(((end[0] + 1, 0), 0))
    for state, (op, arg, *ends) in enumerate(machine):
        y, prime = rows[state], 2 + arg
        to = [min(j, size) for j in ends]
        if op == "inc":
            grow = [*_push(prime), *_op("*")]
            end, _ = canvas.code((left, y), _RIGHT, (0, 0), grow)
            exits.append(((end[0] + 1, y), to[0]))
            continue
        (x, _), colour = canvas.code((left, y), _RIGHT, (0, 0), _transform(prime))
        if prime == 2:
            ways = {_DOWN: (0, to[0]), _UP: (1, to[1])}
        else:
            ways = {_UP: (0, to[0]), _RIGHT: (1, to[1]), _DOWN: (2, to[1])}
        for way, (residue, target) in ways.items():
            code = [*_op("dup", "pop"), *_back(prime, residue)]
            if way != _RIGHT:
                code += [*_push(1 if way == _UP else 3), *_op("pointer")]
            hue, light = _STEPS["dup"]
            first = (colour[0] + hue) % 6, (colour[1] + light) % 3
            end, _ = canvas.code((x + way[0], y + way[1]), way, first, code[1:])
            exits.append(((end[0] + 1, end[1]), target))
    halt = rows[size]
    # The block after ``out`` is an L, whose exits all meet black.
    (x, _), _ = canvas.code((left, halt), _RIGHT, (0, 0), _op("out"))
    canvas.put((x, halt + 1), canvas.codels[x, halt])
    canvas.put((x - 1, halt + 1), canvas.codels[x, halt])

    columns = [max(x for x, _ in canvas.codels) + 4 + 2 * j for j in range(size + 1)]
    bottom = [max(y for _, y in canvas.codels) + 4 + 2 * j for j in range(size + 1)]
    for (x, y), target in exits:
        canvas.white((x, y), (columns[target], y))
    for j in range(size + 1):
        if any(target == j for _, target in exits):
            top = min(y for (_, y), target in exits if target == j)
            canvas.white((columns[j], top), (columns[j], bottom[j]))
            canvas.white((lanes[j], bottom[j]), (columns[j], bottom[j]))
            canvas.white((lanes[j], rows[j]), (lanes[j], bottom[j]))
            canvas.white((lanes[j], rows[j]), (left - 1, rows[j]))
    return canvas.raster()


def _counted(program: Raster) -> str:
    """Return the counters of the printed ``2^a 3^b``."""
    value = int(native_runner(run)(program))
    counts = []
    for prime in (2, 3):
        counts.append(0)
        while value % prime == 0:
            value //= prime
            counts[-1] += 1
    assert value == 1
    return "1" * counts[0] + "0" + "1" * counts[1]


def _tallest(program: Raster) -> int:
    machine = _Machine(program, ScriptedIO(""))
    tallest = 0
    while not machine.halted:
        tallest = max(tallest, len(machine.stack))
        machine.step()
    return tallest


def test_two_items_run_two_counter_machines() -> None:
    tallest: list[int] = []

    def counted(program: Raster) -> str:
        tallest.append(_tallest(program))
        return _counted(program)

    check_compiler(compile_machine, counted)
    assert max(tallest) == 2


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("Piet", compile_machine)
