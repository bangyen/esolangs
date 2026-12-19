"""Two-counter machines in B-tapemark: docs/proofs/turing-completeness.md.

A cell that is written stays, so each step writes the counters again in new rows of
the second grid.  A mark is ``%`` with a ``\\`` below it and a ``%`` right of that.
A ``%`` that runs on a mark swaps the grids and comes back, and going down it turns
right: so a mark is a test, and also joins two ways into one.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from esolangs.languages.b_tapemark.interpreter import run
from tests.interpreters.runner import native_runner
from tests.support.counter_machine import Machine, check_compiler, check_endless

#: The columns between two marks for each one that a counter holds, and the rows
#: between two steps.
_UNIT, _ROWS = 3, 3

type _Point = tuple[int, int]
#: A state, and for the code after a test whether the counter is 0.
type _Name = tuple[int, bool | None]


@dataclass
class _Block:
    """Code that is entered from above and goes right in rows that are new."""

    cells: dict[_Point, str] = field(default_factory=dict)
    x: int = 0
    y: int = 0
    ports: list[int] = field(default_factory=list)
    #: The row that leaves on the right, and the block that it goes to.
    exits: list[tuple[int, _Name]] = field(default_factory=list)

    def right(self, text: str) -> None:
        for char in text:
            self.cells[self.x, self.y] = char
            self.x += 1

    def down(self, text: str) -> None:
        for char in text:
            self.cells[self.x, self.y] = char
            self.y += 1

    def fresh(self) -> None:
        """Go on to a column that is new."""
        self.x = 1 + max(x for x, _ in self.cells)

    def move(self, across: int, down: int = 0) -> None:
        """Move the second grid's marker."""
        if down > 0:
            self.down("\\" + "|" * down)
            self.right("\\")
        elif down:
            self.fresh()
            top = self.y + down - 1
            for y in range(top, self.y + 1):
                self.cells[self.x, y] = "/" if y in (top, self.y) else "|"
            self.cells[self.x + 1, top] = "\\"
            self.x, self.y = self.x + 1, self.y + 1
            self.right("\\")
        if across < 0:
            self.down("\\")
            for char in "/" + "|" * -across:
                self.cells[self.x, self.y] = char
                self.x -= 1
            self.down("/")
            self.right("\\")
        self.right("|" * across)

    def seek(self, way: int) -> None:
        """Go along the second grid's row to the next mark: its blanks run."""
        self.move(way)
        if way > 0:
            self.right("?")
        else:
            self.down("\\")
            self.cells[self.x, self.y] = "/"
            self.cells[self.x - 1, self.y] = "?"
            self.x -= 2
            self.down("/")
            self.right("\\")

    def mark(self) -> None:
        self.right("*%")
        self.move(0, 1)
        self.right("*\\")
        self.move(1)
        self.right("*%")
        self.move(-1, -1)

    def enter(self, ways: int) -> None:
        """Start on the middle mark, from one of some ways."""
        self.ports.append(self.x)
        self.right("\\")
        if ways > 1:
            self.move(0, 1)
            for _ in range(ways - 1):
                self.fresh()
                self.ports.append(self.x)
                self.right("%")
                self.move(-1)
            self.move(0, -1)

    def leave(self, to: int) -> None:
        self.exits.append((self.y, (to, None)))

    def step(self, changes: tuple[int, int]) -> None:
        """Write the three marks again, some rows below."""
        for way, change in zip((1, -1), changes, strict=True):
            self.seek(way)
            self.move(way * change * _UNIT, _ROWS)
            self.mark()
            self.move(-way * change * _UNIT, -_ROWS)
            self.seek(-way)
        self.move(0, _ROWS)
        self.mark()


def _blocks(machine: Machine, start: tuple[int, int]) -> dict[_Name, _Block]:
    first = _Block()
    first.right(">")
    first.mark()
    for way, value in zip((1, -1), start, strict=True):
        first.move(way * (value + 1) * _UNIT)
        first.mark()
        first.move(-way * (value + 1) * _UNIT)
    first.leave(0)
    blocks: dict[_Name, _Block] = {(-1, None): first}
    into = [int(not state) for state in range(len(machine) + 1)]
    for _, _, *targets in machine:
        for to in targets:
            into[to] += 1
    for state, ways in enumerate(into):
        block = blocks[state, None] = _Block()
        block.enter(ways or 1)
        if state == len(machine):
            block.right("!")
            break
        op, arg, *targets = machine[state]
        if op == "out":
            block.right(str(arg))
            block.leave(targets[0])
            continue
        changes = (1, 0) if arg == 0 else (0, 1)
        if op == "inc":
            block.step(changes)
            block.leave(targets[0])
            continue
        way = _UNIT if arg == 0 else -_UNIT
        block.move(way)
        block.down("\\%")
        block.exits = [(block.y - 1, (state, True)), (block.y, (state, False))]
        block.right("\\")
        # A mark right beside the middle one is a 0.
        for zero, to in zip((False, True), targets, strict=True):
            then = blocks[state, zero] = _Block()
            then.enter(1)
            if zero:
                then.move(-way - 1, -1)
            else:
                then.move(-way)
                then.step((-changes[0], -changes[1]))
            then.leave(to)
    return blocks


def compile_machine(machine: Machine, start: tuple[int, int]) -> str:
    """Return the blocks, one above the other, with the ways on their right."""
    blocks = _blocks(machine, start)
    cells: dict[_Point, str] = {}
    ports: dict[_Name, list[_Point]] = {}
    exits: list[tuple[int, _Name]] = []
    row = 0
    for name, block in blocks.items():
        # Each port has a row of its own above the block.
        left = min(x for x, _ in block.cells)
        top = row + len(block.ports) - min(y for _, y in block.cells)
        ports[name] = [(x - left, row + nth) for nth, x in enumerate(block.ports)]
        exits += [(top + y, to) for y, to in block.exits]
        for (x, y), char in block.cells.items():
            cells[x - left, top + y] = char
        row = 1 + max(y for _, y in cells)
    column = 1 + max(x for x, _ in cells)
    for y, to in exits:
        port, above = ports[to].pop()
        cells[column, y] = "/" if above < y else "\\"
        cells[column, above] = "\\" if above < y else "/"
        cells[port, above] = "/"
        column += 1
    return "\n".join(
        "".join(cells.get((x, y), " ") for x in range(column)).rstrip()
        for y in range(row)
    )


@pytest.mark.medium
def test_compiled_two_counter_machines_agree_with_a_simulator() -> None:
    check_compiler(compile_machine, native_runner(run), count=30)


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("B-tapemark", compile_machine)
