"""Interpreter for | (Vertical bar).

Dragoneater67's grid language (wiki rev. 207943): a program counter walks a
cyclic grid over a tape of bits, and its one branch turns it clockwise.

Syntax and execution:
    The source lines are the grid's rows, padded with spaces to the longest;
    both axes wrap.  The counter starts on the top-right cell facing right.
    Each step runs the cell under it, then moves one cell in its heading.

Commands:
    ``>`` ``<``  move the tape pointer right or left.
    ``1`` ``0``  set the cell under the pointer.
    ``?``        if that cell is 1, turn 90 degrees clockwise.
    space        nothing.

Input/output:
    No input and no output, and no halt: the run stops on the first
    configuration that repeats an earlier one, and prints the tape on one
    line, ``Tape: 1 0 [1]``: its cells from the leftmost to the rightmost
    1, the pointer's cell included and bracketed, space-separated; then the
    program counter's row and column, ``Counter: 0 3``, and its direction,
    ``Direction: right``.

Errors:
    ProgramError: an empty grid, or a character other than ``><10?``, space
        and a line break.

Decisions:
    * The tape starts all 0 (unstated).  A generated program writes every
      cell before it reads it, so it answers the same from a tape of 1s.
    * Space is the padding of a short row and does nothing; the page lists
      five instructions and no filler.  A final newline adds no row, and
      any line break Python knows (CR, form feed, U+2028 ...) ends a row.
    * A turn takes effect on the move of the same step: the page runs the
      instruction, "then moves 1 step in its direction".
    * The answer is read at a repeat because the page gives neither a halt
      nor output.  The dump is the whole configuration, in the page's terms:
      the "tape of bits" and its "tape pointer", then the "program counter"
      (``Counter:``, row and column from 0 at the top left) and the
      direction it faces (``Direction:``, ``right`` as the page's start
      "facing the right direction", then ``down``, ``left``, ``up``
      clockwise).  The grid never changes and is not printed.  The first
      repeat is the cycle's entry, so the print does not depend on a
      detector; a generated program ends on a cycle that neither moves the
      pointer nor changes the tape, with every cell but the answer's 0.
"""

from collections.abc import Mapping
from typing import Any, NamedTuple

from esolangs.languages.vertical_bar.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

_COMMANDS = frozenset("><10? ")

#: Row and column steps, clockwise from right.
_HEADINGS = ((0, 1), (1, 0), (0, -1), (-1, 0))
#: The headings' names, as the page names the first ("the right direction").
_DIRECTIONS = ("right", "down", "left", "up")

#: A tape side as a linked stack, nearest cell first.  No stack ends in a 0:
#: a 0 pushed onto an empty side is dropped, so equal tapes are equal values.
type _Side = tuple[int, _Side] | None

#: ``(row, column, heading, pointer, left, cell, right)``.
type _State = tuple[int, int, int, int, _Side, int, _Side]


class _Grid(NamedTuple):
    rows: tuple[str, ...]
    width: int


def _parse(code: str) -> _Grid:
    lines = code.splitlines()
    width = max(map(len, lines), default=0)
    if not width:
        raise syntax_error("an empty grid", "write at least one instruction")
    for y, line in enumerate(lines):
        for x, c in enumerate(line):
            if c not in _COMMANDS:
                raise syntax_error(
                    f"unknown instruction {c!r} at row {y}, column {x}",
                    "use only > < 1 0 ? and spaces",
                )
    return _Grid(tuple(line.ljust(width) for line in lines), width)


def _push(value: int, side: _Side) -> _Side:
    return side if value == 0 and side is None else (value, side)


def _advance(state: _State, grid: _Grid) -> _State:
    """Return the state after one command.  Pure."""
    y, x, heading, pointer, left, cell, right = state
    c = grid.rows[y][x]
    if c == ">":
        left = _push(cell, left)
        cell, right = right if right is not None else (0, None)
        pointer += 1
    elif c == "<":
        right = _push(cell, right)
        cell, left = left if left is not None else (0, None)
        pointer -= 1
    elif c == "1":
        cell = 1
    elif c == "0":
        cell = 0
    elif c == "?" and cell:
        heading = (heading + 1) % 4
    dy, dx = _HEADINGS[heading]
    return (
        (y + dy) % len(grid.rows),
        (x + dx) % grid.width,
        heading,
        pointer,
        left,
        cell,
        right,
    )


def _cells(side: _Side) -> list[int]:
    out = []
    while side is not None:
        out.append(side[0])
        side = side[1]
    return out


_WORKSPACE_MODEL = WorkspaceModel("vertical-bar-v1", ("tape", "pointer", "counter"))


class _Machine:
    """One run: the counter, and the tape as two stacks around the pointer."""

    def __init__(self, code: str | _Grid, io: IO | None = None) -> None:
        self.io = io if io is not None else IO()
        self.grid = code if isinstance(code, _Grid) else _parse(code)
        self._state: _State = (0, self.grid.width - 1, 0, 0, None, 0, None)
        self._writer = _BufferedOutput()
        #: Side numbers: by (cell, number below), and by node, kept alive so
        #: an ``id`` is not reused.  Equal sides get one number.
        self._numbers: dict[tuple[int, int], int] = {}
        self._numbered: dict[int, tuple[_Side, int]] = {}
        #: Every configuration's key so far: one O(1) key a step.
        self._seen = {self._key()}
        self.halted = False

    @property
    def ip(self) -> tuple[int, int]:
        """The counter's row and column."""
        return self._state[0], self._state[1]

    @property
    def memory(self) -> list[int]:
        """The tape from its leftmost to its rightmost 1, pointer included."""
        _, _, _, _, left, cell, right = self._state
        return [*reversed(_cells(left)), cell, *_cells(right)]

    def _number(self, side: _Side) -> int:
        fresh = []
        while side is not None and id(side) not in self._numbered:
            fresh.append(side)
            side = side[1]
        number = 0 if side is None else self._numbered[id(side)][1]
        for node in reversed(fresh):
            number = self._numbers.setdefault((node[0], number), len(self._numbers) + 1)
            self._numbered[id(node)] = node, number
        return number

    def _key(self) -> tuple[int, ...]:
        """Return a key equal exactly when the configurations are."""
        y, x, heading, pointer, left, cell, right = self._state
        return y, x, heading, pointer, self._number(left), cell, self._number(right)

    def snapshot(self) -> tuple[object, ...]:
        """Return the configuration's key, and whether the run has stopped."""
        accepted = self._writer.accepted
        return (
            (self._key(), self.halted, accepted)
            if accepted
            else (
                self._key(),
                self.halted,
            )
        )

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the tape, pointer and counter."""
        y, x, heading, pointer, left, _, _ = self._state
        first = pointer - len(_cells(left))
        return WorkspaceSnapshot(
            _WORKSPACE_MODEL, ((first, tuple(self.memory)), pointer, (y, x, heading))
        )

    def step(self) -> None:
        """Run one command; on a repeated configuration, print and halt."""
        if self.halted:
            return
        self._state = _advance(self._state, self.grid)
        key = self._key()
        if key in self._seen:
            self._writer.write(self.io, self.render())
            self.halted = True
        else:
            self._seen.add(key)

    def render(self) -> str:
        """``Tape:`` and the cells as 0s and 1s, the pointer's bracketed.

        Then the program counter's row and column and its direction.
        """
        y, x, heading, _, left, cell, right = self._state
        cells = [
            *map(str, reversed(_cells(left))),
            f"[{cell}]",
            *map(str, _cells(right)),
        ]
        return dump_text(
            f"Tape: {' '.join(cells)}",
            f"Counter: {y} {x}",
            f"Direction: {_DIRECTIONS[heading]}",
        )


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; each run gets a fresh machine."""
    source = require_text_source(source, options, "vertical_bar")
    grid = _parse(source)
    return RuntimePlan(lambda io: _Machine(grid, io), lambda io: _execute(grid, io))


def _execute(code: str | _Grid, io: IO) -> CompletionReport:
    """Step to the first repeated configuration, which prints the tape."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run ``code`` until it repeats, then print the tape."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
