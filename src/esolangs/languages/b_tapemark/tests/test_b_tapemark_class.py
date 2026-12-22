"""Machines with a tape of bits in B-tapemark: docs/proofs/turing-completeness.md.

A cell that is written stays, so a tape is the columns of the second grid, and the
last mark in a column tells what is in it now.  A mark is ``%`` with a ``\\`` below it
and a ``%`` right of that.  A ``%`` that runs on a mark swaps the grids and comes back,
and going down it turns right: so a mark is a test, and also joins two ways into one.

``_OldBlock`` is for the reading in which the marker of the grid that ran the swap
moves.  There a swap back runs the next command, on the far side of the mark.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import ClassVar

import pytest

from esolangs.languages.b_tapemark.interpreter import _Machine
from esolangs.runtime.io import ScriptedIO
from tests.support.bit_steps import Step, lower
from tests.support.counter_machine import (
    REPORTING,
    Machine,
    check_endless,
)
from tests.support.two_stacks import check_stacks

#: The columns from a cell of the tape to the next, and to a mark beside it.
_CELL, _SIDE = 9, 3

type _Point = tuple[int, int]
#: A step, and which part of it.
type _Name = tuple[int, str]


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
            self.climb("|" * -down)
        if across < 0:
            self.down("\\")
            for char in "/" + "|" * -across:
                self.cells[self.x, self.y] = char
                self.x -= 1
            self.down("/")
            self.right("\\")
        self.right("|" * across)

    def seek(self, way: int) -> None:
        """Go along the second grid's column to the next mark: its blanks run."""
        self.move(0, way)
        if way > 0:
            self.down("\\?")
            self.right("\\")
        else:
            self.climb("?")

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
        self.exits.append((self.y, (to, "")))

    def climb(self, text: str) -> None:
        """Run the text going up, in a column that is new."""
        self.fresh()
        top = self.y - len(text) - 1
        for y, char in enumerate(f"/{text[::-1]}/", top):
            self.cells[self.x, y] = char
        self.cells[self.x + 1, top] = "\\"
        self.x, self.y = self.x + 1, self.y + 1
        self.right("\\")

    def put(self, *, bit: bool = False, last: bool = False) -> None:
        """Write a cell of the tape, with a mark on one side for a 1 or the last."""
        self.right("*%")
        if bit or last:
            way = _SIDE if bit else -_SIDE
            self.move(way)
            self.mark()
            self.move(-way)

    def branch(self, way: int, there: _Name, gone: _Name) -> None:
        """Leave by one of two rows, as there is a mark on that side or not."""
        self.move(way)
        self.down("\\%")
        self.exits = [(self.y - 1, there), (self.y, gone)]
        self.right("\\")

    def back(self, way: int, *, there: bool) -> None:
        self.move(-way - 1 if there else -way, -1 if there else 0)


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
        self.move(0, -way)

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

    def branch(self, way: int, there: _Name, gone: _Name) -> None:
        self.move(way, 2)
        self.right("%")
        self.down("\\")
        self.exits = [(self.y - 1, there), (self.y, gone)]
        self.right("\\")

    def back(self, way: int, *, there: bool) -> None:
        self.move(-way, -4 if there else -2)


def _blocks(
    steps: list[Step], new: type[_Block], ways: Mapping[_Name, int]
) -> dict[_Name, _Block]:
    """Return a block for each step, and for what follows its tests.

    Each starts and ends on the mark for the head, below all marks in its column.  The
    next one above is the cell.
    """
    blocks: dict[_Name, _Block] = {}
    down = new.rows

    def block(state: int, part: str = "") -> _Block:
        made = blocks[state, part] = new()
        if state >= 0:
            made.enter(ways.get((state, part)) or 1)
        return made

    def tested(state: int, part: str, side: int) -> _Block:
        """Return a block after a test, which is back on the head's mark."""
        made = block(state, part)
        made.back(side, there=part in ("one", "last"))
        made.seek(1)
        return made

    first = block(-1)
    first.right(">")
    first.put()
    first.move(_CELL)
    first.put(last=True)
    first.move(-_CELL, down)
    first.mark()
    first.leave(0)
    for state, (kind, arg, to) in enumerate(steps):
        here = block(state)
        if kind == "out":
            here.right(str(arg))
            here.leave(to)
        elif kind == "write":
            here.move(0, down)
            here.put(bit=bool(arg))
            here.move(0, down)
            here.mark()
            here.leave(to)
        else:
            here.seek(-1)
            here.branch(_SIDE, (state, "one"), (state, "zero"))
            for part, then in (("one", arg), ("zero", to)):
                after = tested(state, part, _SIDE)
                if kind == "test":
                    after.leave(then)
                    continue
                # The cell goes below this mark, so as to be found again.
                after.move(0, down)
                after.put(bit=part == "one")
                after.move(arg * _CELL, down)
                after.mark()
                after.exits.append((after.y, (state, "moved")))
            if kind == "move":
                moved = block(state, "moved")
                if arg < 0:
                    moved.leave(to)
                    continue
                moved.seek(-1)
                moved.branch(-_SIDE, (state, "last"), (state, "inside"))
                tested(state, "inside", -_SIDE).leave(to)
                last = tested(state, "last", -_SIDE)
                last.move(0, down)
                last.put()
                last.move(_CELL)
                last.put(last=True)
                last.move(-_CELL, down)
                last.mark()
                last.leave(to)
    block(len(steps)).right("!")
    return blocks


def compile_machine(
    machine: Machine, start: tuple[int, int], new: type[_Block] = _Block
) -> str:
    """Return the blocks, one above the other, with the ways on their right."""
    steps = lower(machine, start)
    plain = _blocks(steps, new, {})
    ways = Counter(to for block in plain.values() for _, to in block.exits)
    blocks = _blocks(steps, new, ways)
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
        row = 1 + top + max(y for _, y in block.cells)
    column = 1 + max(x for x, _ in cells)
    for y, to in exits:
        port, above = ports[to].pop()
        cells[column, y] = "/" if above < y else "\\"
        cells[column, above] = "\\" if above < y else "/"
        cells[port, above] = "/"
        column += 1
    grid = [[" "] * column for _ in range(row)]
    for (x, y), char in cells.items():
        grid[y][x] = char
    return "\n".join("".join(line).rstrip() for line in grid)


def _stacks(code: str, moves: str) -> str:
    """Return both stacks from the top, by the last mark in each column."""
    machine = _Machine(code, ScriptedIO(""), swap_marker=moves)
    while not machine.halted:
        machine.step()
    marks = {at for at, char in machine.state.grids[1].snapshot_items() if char == "%"}
    home = code.splitlines()[0].index(">")
    last: dict[int, int] = {}
    for x, y in marks:
        last[x - home] = max(y, last.get(x - home, 0))

    def one(cell: int) -> bool:
        at = cell * _CELL
        return at in last and (home + at + _SIDE, last[at]) in marks

    shown = ""
    for first in (4, 5):
        stack, at = "", first
        while one(at):
            stack, at = str(int(one(at + 2))) + stack, at + 4
        shown += stack
    return shown


@pytest.mark.parametrize(
    ("moves", "new"),
    [
        pytest.param("new", _Block, marks=pytest.mark.medium),
        pytest.param("old", _OldBlock, marks=pytest.mark.slow),
    ],
)
def test_compiled_machines_agree_with_a_simulator(
    moves: str, new: type[_Block]
) -> None:
    check_stacks(
        lambda machine, start: compile_machine(machine[:-REPORTING], start, new),
        lambda code: _stacks(code, moves),
        count=4,
        long=3,
        final=lambda a, b: a[::-1] + b[::-1],
    )


def test_a_machine_that_never_halts_runs_forever() -> None:
    check_endless("B-tapemark", compile_machine)
