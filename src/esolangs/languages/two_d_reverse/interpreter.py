r"""Interpreter for 2D-Reverse.

Syntax and execution:
    The program is a grid, padded to a rectangle, that the program pointer
    crosses from the ``$`` heading east, wrapping at the edges.  Two infinite
    2D memory spaces hold a pair of integers (horizontal, vertical) per cell,
    all zero at the start, each with its own pointer.

        ``/`` ``\``  mirrors
        ``1`` ``2``  move memory pointer 1 or 2 the way the program pointer goes
        ``s``        swap the cells under the two memory pointers
        ``X``        ``/`` if memory 1's cell is (0, 0), else ``\``
        ``x``        ``\`` if memory 1's horizontal value is 0, else ``/``
        ``+``        adjust memory 1's cell one step the way the pointer goes
                     (east +1 horizontal, north +1 vertical)
        ``=``        memory 1's horizontal value ^= memory 2's
        ``C``        rotate memory 1's cell: heading east by -i, west by +i
        ``;``        jump to the command past the next ``;`` ahead, wrapping
        ``@``        halt
        ``$`` ``.`` space  nothing

Input/output:
    No input.  At halt both memory spaces are printed, one line each,
    ``Memory 1:`` then ``Memory 2:``, each listing its cells
    space-separated as ``(x,y)=(horizontal,vertical)``, the cell under that
    space's pointer bracketed: ``Memory 1: (0,0)=(1,0) [(1,0)=(0,1)]``.
    Listed are every non-zero cell and the pointer's cell, north to south,
    then west to east (y grows north); every cell not listed is (0,0).
    A last line gives the program pointer's direction, ``Direction: E``
    (one of N, S, E, W).

Errors:
    ProgramError: a character that is not a command, or no ``$`` or more
        than one.

Decisions:
    * The page has no I/O, so the whole memory state at halt is this
      package's output: both memory spaces, every non-zero cell with its
      position, and each pointer's cell bracketed (listed even when zero).
      The labels are the page's head noun ("There are 2 memory-spaces")
      with its index, as it numbers the "first" and "second memory
      pointer": ``Memory 1``, ``Memory 2``, the shortest unambiguous term;
      values are written as its pairs are, "(0,0) W = (-1,0)".
      The program pointer's direction comes last, as the page writes it, "a
      direction (N, S, E, W)"; the program pointer is on the ``@`` it
      halted at.
    * ``@`` halts when the pointer reaches it: the page's examples end
      there ("Move memory pointer right" is ``$1@``).
    * Rows are padded with spaces to the longest; the pointer wraps at the
      padded rectangle.
    * A second ``$`` is refused: "It starts at the $" names one start, and
      the page does not say which of several would win.
    * A character that is not a listed command is refused, not a no-op.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ProgramError
from esolangs.languages.two_d_reverse.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text

type _Cell = tuple[int, int]
#: Pointer column, row, heading (index into _STEP), memory pointers 1 and 2,
#: halted.
type _State = tuple[int, int, int, _Cell, _Cell, bool]
#: Writes: (memory space 0 or 1, cell, value).
type _Writes = tuple[tuple[int, _Cell, _Cell], ...]

#: Headings E, N, W, S as (dx, dy) on screen: north is up, row - 1.
_STEP = ((1, 0), (0, -1), (-1, 0), (0, 1))
#: ``/`` turns E<->N and W<->S; ``\`` turns E<->S and W<->N.
_SLASH = (1, 0, 3, 2)
_BACK = (3, 2, 1, 0)
_COMMANDS = frozenset("/\\12$@sX+=xC;. ")
_ZERO = (0, 0)


class _Image:
    """The padded grid, the start, and each ``;``'s jump target per heading."""

    def __init__(self, source: str) -> None:
        rows = source_lines(source) or [""]
        self.width = max(map(len, rows))
        self.height = len(rows)
        self.grid = [row.ljust(self.width) for row in rows]
        starts = []
        for y, row in enumerate(self.grid):
            for x, c in enumerate(row):
                if c not in _COMMANDS:
                    raise ProgramError(f"{c!r} at row {y + 1} is not a command")
                if c == "$":
                    starts.append((x, y))
        if len(starts) != 1:
            raise ProgramError("a program needs exactly one $")
        self.start = starts[0]
        #: (x, y, heading) of a ``;`` -> the next ``;`` ahead, wrapping.
        self.jump: dict[tuple[int, int, int], _Cell] = {}
        for y, row in enumerate(self.grid):
            self._link([(x, y) for x, c in enumerate(row) if c == ";"], 0, 2)
        for x in range(self.width):
            col = [(x, y) for y in range(self.height) if self.grid[y][x] == ";"]
            self._link(col, 3, 1)

    def _link(self, cells: list[_Cell], forward: int, backward: int) -> None:
        for k, cell in enumerate(cells):
            self.jump[(*cell, forward)] = cells[(k + 1) % len(cells)]
            self.jump[(*cell, backward)] = cells[k - 1]


def _advance(
    state: _State, image: _Image, m1: Mapping[_Cell, _Cell], m2: Mapping[_Cell, _Cell]
) -> tuple[_State, _Writes]:
    """Run the command under the pointer and step on; return the writes made."""
    x, y, d, p1, p2, _ = state
    c = image.grid[y][x]
    v = m1.get(p1, _ZERO)
    writes: _Writes = ()
    dx, dy = _STEP[d]
    if c == "@":
        return (x, y, d, p1, p2, True), ()
    if c == "/" or (c == "X" and v == _ZERO) or (c == "x" and v[0] != 0):
        d = _SLASH[d]
    elif c in "\\Xx":
        d = _BACK[d]
    elif c == "1":
        p1 = (p1[0] + dx, p1[1] - dy)
    elif c == "2":
        p2 = (p2[0] + dx, p2[1] - dy)
    elif c == "+":
        writes = ((0, p1, (v[0] + dx, v[1] - dy)),)
    elif c == "s":
        writes = ((0, p1, m2.get(p2, _ZERO)), (1, p2, v))
    elif c == "=":
        writes = ((0, p1, (v[0] ^ m2.get(p2, _ZERO)[0], v[1])),)
    elif c == "C" and dy == 0:
        writes = ((0, p1, (v[1], -v[0]) if dx > 0 else (-v[1], v[0])),)
    elif c == ";":
        x, y = image.jump[(x, y, d)]
    dx, dy = _STEP[d]
    return ((x + dx) % image.width, (y + dy) % image.height, d, p1, p2, False), writes


def _dump(memories: tuple[dict[_Cell, _Cell], ...], state: _State) -> str:
    """Both memory spaces (each pointer's cell bracketed), then the direction."""
    lines = []
    for k, (memory, pointer) in enumerate(zip(memories, state[3:5], strict=True)):
        cells = []
        for x, y in sorted({*memory, pointer}, key=lambda cell: (-cell[1], cell[0])):
            h, v = memory.get((x, y), _ZERO)
            cell = f"({x},{y})=({h},{v})"
            cells.append(f"[{cell}]" if (x, y) == pointer else cell)
        lines.append(f"Memory {k + 1}: " + " ".join(cells))
    lines.append(f"Direction: {'ENWS'[state[2]]}")
    return dump_text(*lines)


_WORKSPACE_MODEL = WorkspaceModel(
    "two-d-reverse-v1",
    (
        "memory_1",
        "memory_2",
        "pointer",
        "heading",
        "pointers",
        "printed",
        "input_cursor",
    ),
)


class _Machine:
    """The program pointer, both memory spaces and their pointers."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = _Image(code) if isinstance(code, str) else code
        x, y = self.image.start
        self.state: _State = (x, y, 0, _ZERO, _ZERO, False)
        self.memories: tuple[dict[_Cell, _Cell], dict[_Cell, _Cell]] = ({}, {})
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether ``@`` has run and the cells are printed."""
        return self.printed

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        x, y, d, p1, p2, _ = self.state
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            memory_1=frozenset(self.memories[0].items()),
            memory_2=frozenset(self.memories[1].items()),
            pointer=(x, y),
            heading=d,
            pointers=(p1, p2),
            printed=(
                WorkspaceVariant("pending_output", (self.printed, accepted))
                if accepted
                else self.printed
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state, rendered flat so hashing never recurses."""
        boundary = (
            self.state,
            frozenset(self.memories[0].items()),
            frozenset(self.memories[1].items()),
            self.printed,
            self.io.progress(),
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Run one command; at ``@`` print both memory spaces."""
        if self.halted:
            return
        if self.state[5]:
            self._writer.write(self.io, _dump(self.memories, self.state))
            self.printed = True
            return
        self.state, writes = _advance(self.state, self.image, *self.memories)
        for space, cell, value in writes:
            if value == _ZERO:
                self.memories[space].pop(cell, None)
            else:
                self.memories[space][cell] = value


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; allocate state per invocation."""
    image = _Image(require_text_source(source, options, "two_d_reverse"))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run the program and print both memory spaces at halt."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and print both memory spaces at halt."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
