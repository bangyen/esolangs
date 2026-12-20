"""Two-counter machines in B-tapemark: docs/proofs/turing-completeness.md.

A cell that is written stays, so each step writes the counters again in new rows of
the second grid.  A mark is ``%`` with a ``\\`` below it and a ``%`` right of that.
A ``%`` that runs on a mark swaps the grids and comes back, and going down it turns
right: so a mark is a test, and also joins two ways into one.

``_OldBlock`` is for the reading in which the marker of the grid that ran the swap
moves.  There a swap back runs the next command, on the far side of the mark.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar

import pytest

from esolangs.languages.b_tapemark.interpreter import run
from tests.interpreters.runner import run_program
from tests.support.counter_machine import Machine, check_compiler, check_endless

#: The columns between two marks for each one that a counter holds.
_UNIT = 3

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
    #: The rows between two steps.
    rows: ClassVar[int] = 3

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
            self.move(way * change * _UNIT, self.rows)
            self.mark()
            self.move(-way * change * _UNIT, -self.rows)
            self.seek(-way)
        self.move(0, self.rows)
        self.mark()

    def branch(self, way: int, state: int) -> None:
        """Leave by one of two rows.  A mark right beside the middle one is a 0."""
        self.move(way)
        self.down("\\%")
        self.exits = [(self.y - 1, (state, True)), (self.y, (state, False))]
        self.right("\\")

    def back(self, way: int, *, zero: bool) -> None:
        self.move(-way - 1 if zero else -way, -1 if zero else 0)


class _OldBlock(_Block):
    """A mark is ``%`` at the top, and this below it, with blanks as dots::

        \\%.
        \\%.
        %.%

    A ``%`` on the first ``\\`` leaves right of the first row if it goes down, and of
    the second if it goes right, and goes on to the right.  On the second ``\\``, going
    right, it leaves below the ``%`` and goes down.
    """

    rows: ClassVar[int] = 6

    def seek(self, way: int) -> None:
        super().seek(way)
        self.move(-way)

    def mark(self) -> None:
        x = y = 0
        marks = [(0, 0), (0, 1), (1, 1), (0, 2), (1, 2), (0, 3), (2, 3)]
        for (to, down), char in zip(marks, "%\\%\\%%%", strict=True):
            if (to, down) != (x, y):
                self.move(to - x, down - y)
            self.right("*" + char)
            x, y = to, down
        self.move(-x, -y)

    def enter(self, ways: int) -> None:
        self.ports.append(self.x)
        self.right("\\")
        for _ in range(ways - 1):
            # One way comes from the left and one from above.  Then both go down to
            # the last ``%``.
            self.move(0, 1)
            self.fresh()
            self.right("%")
            self.ports.append(self.x)
            self.y -= 2
            self.down("|%\\?")
            self.right("\\")
            self.move(-2, -4)

    def branch(self, way: int, state: int) -> None:
        self.move(way, 2)
        self.right("%")
        self.down("\\")
        self.exits = [(self.y - 1, (state, True)), (self.y, (state, False))]
        self.right("\\")

    def back(self, way: int, *, zero: bool) -> None:
        self.move(-way, -4 if zero else -2)


def _blocks(
    machine: Machine, start: tuple[int, int], new: type[_Block]
) -> dict[_Name, _Block]:
    first = new()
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
        block = blocks[state, None] = new()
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
        block.branch(way, state)
        for zero, to in zip((False, True), targets, strict=True):
            then = blocks[state, zero] = new()
            then.enter(1)
            then.back(way, zero=zero)
            if not zero:
                then.step((-changes[0], -changes[1]))
            then.leave(to)
    return blocks


def compile_machine(
    machine: Machine, start: tuple[int, int], new: type[_Block] = _Block
) -> str:
    """Return the blocks, one above the other, with the ways on their right."""
    blocks = _blocks(machine, start, new)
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
@pytest.mark.parametrize(("moves", "new"), [("new", _Block), ("old", _OldBlock)])
def test_compiled_two_counter_machines_agree_with_a_simulator(
    moves: str, new: type[_Block]
) -> None:
    check_compiler(
        lambda machine, start: compile_machine(machine, start, new),
        lambda code: run_program(run, code, swap_marker=moves),
        count=30,
    )


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("B-tapemark", compile_machine)
