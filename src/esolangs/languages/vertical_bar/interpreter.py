"""Interpreter for | (Vertical bar).

Dragoneater67's grid language (wiki rev. 207943): a program counter walks a
cyclic grid over a tape of bits, and its one branch turns it clockwise.

Syntax and execution:
    The source lines are the grid's rows, all one length; both axes wrap.
    The counter starts on the top-right cell facing right.  Each step runs
    the cell under it, then moves one cell in its heading.

Commands:
    ``>`` ``<``  move the tape pointer right or left.
    ``1`` ``0``  set the cell under the pointer.
    ``?``        if that cell is 1, turn 90 degrees clockwise.

Input/output:
    No input and no output, and no halt: the run stops on the first
    configuration that repeats an earlier one, and prints the tape on one
    line, ``Tape: 1 0 [1]``: its cells from the leftmost to the rightmost
    1, the pointer's cell included and bracketed, space-separated; then the
    program counter's row and column, ``Counter: 0 3``, and its direction,
    ``Direction: right``.

Errors:
    ProgramError: an empty grid, rows of different lengths, or a character
        other than ``><10?`` and a line break, a space included.

Decisions:
    * The tape starts all 0 (unstated).  A generated program writes every
      cell before it reads it, so it answers the same from a tape of 1s.
    * Every cell is one of the five instructions: the page's program is "a
      cyclic grid of instructions", and its table lists ``>`` ``<`` ``1``
      ``0`` ``?`` and no blank, so a space is an error and a short row, which
      would need one, is too.  A final newline adds no row, and any line
      break Python knows (CR, form feed, U+2028 ...) ends a row.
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

import re
from collections.abc import Mapping
from functools import lru_cache
from typing import Any, NamedTuple

from esolangs.languages.vertical_bar.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

_COMMANDS = frozenset("><10?")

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
    lines = source_lines(code)
    width = max(map(len, lines), default=0)
    if not width:
        raise syntax_error("an empty grid", "write at least one instruction")
    for y, line in enumerate(lines):
        if not _COMMANDS.issuperset(line):
            x, c = next((x, c) for x, c in enumerate(line) if c not in _COMMANDS)
            raise syntax_error(
                f"unknown instruction {c!r} at row {y}, column {x}",
                "use only the five instructions > < 1 0 ?",
            )
        if len(line) != width:
            raise syntax_error(
                f"row {y} has {len(line)} cells, not {width}",
                "give every row the same length: the grid has no blank cell",
            )
    return _Grid(tuple(lines), width)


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

    def finish(self) -> None:
        """Run to the first repeated configuration, print it and halt.

        As :meth:`step` until it halts, from a machine that has not stepped, and
        by it where :func:`_first_repeat` gives up.
        """
        if self.halted:
            return
        state = _first_repeat(self.grid)
        if state is not None:
            self._state = state
            self._writer.write(self.io, self.render())
            self.halted = True
        while not self.halted:
            self.step()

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


#: A straight run's effect: its steps, the pointer's move, the least and most
#: offsets it reaches, and the runs of cells it writes, by offset.
type _Effect = tuple[int, int, int, int, tuple[tuple[int, bytes], ...]]


@lru_cache(maxsize=4096)
def _effect(commands: str) -> _Effect:
    """Return the effect of ``commands``, a run of ``<`` ``>`` ``0`` ``1``."""
    offset = least = most = 0
    written: dict[int, int] = {}
    for c in commands:
        if c == ">":
            offset += 1
            most = max(most, offset)
        elif c == "<":
            offset -= 1
            least = min(least, offset)
        else:
            written[offset] = c == "1"
    runs: list[tuple[int, bytearray]] = []
    for at in sorted(written):
        if runs and runs[-1][0] + len(runs[-1][1]) == at:
            runs[-1][1].append(written[at])
        else:
            runs.append((at, bytearray([written[at]])))
    return (
        len(commands),
        offset,
        least,
        most,
        tuple((at, bytes(cells)) for at, cells in runs),
    )


class _Tape:
    """The tape as bytes, cell ``pointer`` at ``base + pointer``."""

    def __init__(self, cells: bytes = b"", first: int = 0) -> None:
        self.base = 16 - first
        self.cells = bytearray(16) + bytearray(cells) + bytearray(16)

    def reach(self, least: int, most: int) -> None:
        """Make cells ``least`` to ``most`` exist."""
        if least + self.base < 0:
            grow = len(self.cells) - least - self.base
            self.cells[:0] = bytes(grow)
            self.base += grow
        if most + self.base >= len(self.cells):
            self.cells.extend(bytes(most + self.base + len(self.cells)))

    def key(self) -> tuple[int, bytes]:
        """The first 1's cell and the cells from it to the last 1."""
        cells = bytes(self.cells)
        trimmed = cells.lstrip(b"\0")
        if not trimmed:
            return 0, b""
        return len(cells) - len(trimmed) - self.base, trimmed.rstrip(b"\0")


#: The tape :func:`_first_repeat` holds, and the cells its keys hold in all.
_FAST_CELLS = 1 << 16
_FAST_BYTES = 1 << 24

#: The counter's row, column and heading, the pointer, then the tape's key.
type _Key = tuple[int, int, int, int, int, bytes]


#: The first cell that is not a ``?``.
_NOT_TURN = re.compile(r"[^?]")


class _Runner:
    """One configuration over a byte tape: the fast path of :class:`_Machine`."""

    def __init__(self, grid: _Grid, at: _Key) -> None:
        self.rows, self.width = grid.rows, grid.width
        #: Each row and column by (vertical, index, forward), in running order.
        self.lines: dict[tuple[int, int, bool], str] = {}
        self.cells = ""
        self.y, self.x, self.heading, self.pointer, lead, cells = at
        self.tape = _Tape(cells, lead)
        self.tape.reach(self.pointer, self.pointer)

    def key(self) -> _Key:
        """Return a key equal exactly when the configurations are."""
        return self.y, self.x, self.heading, self.pointer, *self.tape.key()

    def step(self) -> None:
        """Take one step."""
        c, tape = self.rows[self.y][self.x], self.tape
        if c == ">":
            self.pointer += 1
            tape.reach(self.pointer, self.pointer)
        elif c == "<":
            self.pointer -= 1
            tape.reach(self.pointer, self.pointer)
        elif c in "01":
            tape.cells[tape.base + self.pointer] = c == "1"
        elif c == "?" and tape.cells[tape.base + self.pointer]:
            self.heading = (self.heading + 1) % 4
        dy, dx = _HEADINGS[self.heading]
        self.y = (self.y + dy) % len(self.rows)
        self.x = (self.x + dx) % self.width

    def _line(self) -> str:
        """The row or column the counter heads along, in the order it runs it."""
        vertical, forward = self.heading % 2, self.heading < 2
        at = (vertical, self.x if vertical else self.y, forward)
        line = self.lines.get(at)
        if line is None:
            if vertical:
                if not self.cells:
                    self.cells = "".join(self.rows)
                line = self.cells[self.x :: self.width]
            else:
                line = self.rows[self.y]
            line = self.lines[at] = line if forward else line[::-1]
        return line

    def run(self) -> int:
        """Run straight to the next kept configuration; return the steps taken.

        Kept: on a ``?`` over a 1, which turns, or on the first cell of the line
        the counter heads along.  A run of ``?`` over a 0 does nothing, and no
        cell is written inside it, so it is passed in one jump; each stretch
        between two ``?`` is one :func:`_effect`.
        """
        vertical, forward = self.heading % 2, self.heading < 2
        line = self._line()
        size = len(line)
        at = self.y if vertical else self.x
        pos = at if forward else size - 1 - at
        # The line's first cell, where a run along it stops, as ``pos`` counts.
        limit = size if forward else size - 1
        tape, steps = self.tape, 0
        while pos % size != limit % size:
            if line[pos] == "?":
                if tape.cells[tape.base + self.pointer]:
                    break
                found = _NOT_TURN.search(line, pos)
                end = min(found.start() if found else size, limit)
            else:
                end = line.find("?", pos)
                end = min(end if end >= 0 else size, limit)
                _, move, least, most, writes = _effect(line[pos:end])
                tape.reach(self.pointer + least, self.pointer + most)
                for offset, cells in writes:
                    start = tape.base + self.pointer + offset
                    tape.cells[start : start + len(cells)] = cells
                self.pointer += move
            steps += end - pos
            pos = end % size
        at = pos if forward else size - 1 - pos
        if vertical:
            self.y = at
        else:
            self.x = at
        return steps

    def state(self) -> _State:
        """Return the configuration as :class:`_Machine` keeps it."""
        tape = self.tape
        at = tape.base + self.pointer
        left: _Side = None
        for value in tape.cells[:at].lstrip(b"\0"):
            left = value, left
        right: _Side = None
        for value in reversed(tape.cells[at + 1 :].rstrip(b"\0")):
            right = value, right
        cell = tape.cells[at]
        return self.y, self.x, self.heading, self.pointer, left, cell, right


def _first_repeat(grid: _Grid) -> _State | None:
    """Return the first configuration that repeats an earlier one.

    The fast path of :meth:`_Machine.step`'s loop, the same configuration.  Only
    the configurations :meth:`_Runner.kept` names are kept, on a ``?`` over a 1
    or at the start of the line the counter heads along: every cycle passes one,
    as a cycle with a turn turns on a ``?`` over a 1 and one without runs round
    its line.  A ``?`` over a 0 is not kept: filled grids are nearly all ``?``,
    and a key a cell there passed :data:`_FAST_BYTES` and gave up.  The first
    configuration is kept too.  Between two stops (each ``?``, each line's start)
    the counter runs straight, one :func:`_effect`.  The first kept one seen
    again, at step k and first at step s, gives the period p = k - s; the cycle
    starts after the kept step before s, as a repeat from there would have been
    seen sooner, keeping being a function of the configuration.  Two runs p steps
    apart from there meet at the first repeat.

    A key holds the tape, so None past :data:`_FAST_CELLS` cells or
    :data:`_FAST_BYTES` kept: :meth:`_Machine.step`'s keys stay O(1) a step.
    """
    runner = _Runner(grid, (0, grid.width - 1, 0, 0, 0, b""))
    #: Each kept configuration's key and step, in the order first seen.
    stops: list[tuple[_Key, int]] = [(runner.key(), 0)]
    seen = {stops[0][0]: 0}
    count = kept = 0
    while True:
        runner.step()
        count += 1 + runner.run()
        now = runner.key()
        first = seen.setdefault(now, len(stops))
        if first < len(stops):
            break
        stops.append((now, count))
        kept += len(now[-1])
        if kept > _FAST_BYTES or len(runner.tape.cells) > _FAST_CELLS:
            return None
    start = stops[max(first - 1, 0)][0]
    behind, ahead = _Runner(grid, start), _Runner(grid, start)
    for _ in range(count - stops[first][1]):
        ahead.step()
    while behind.key() != ahead.key():
        behind.step()
        ahead.step()
    return ahead.state()


def _execute(code: str | _Grid, io: IO) -> CompletionReport:
    """Step to the first repeated configuration, which prints the tape."""
    machine = _Machine(code, io)
    machine.finish()
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run ``code`` until it repeats, then print the tape."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
