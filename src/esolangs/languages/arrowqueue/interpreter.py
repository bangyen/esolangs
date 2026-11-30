"""Interpreter for ArrowQueue.

A 2D queue-based tarpit after Re:direction: ``*`` turns the IP clockwise,
``~`` pushes the current direction, ``+`` pops and points the IP that way;
the program halts on an empty pop or off the grid.  There is no input; the
queue is dumped when the run ends, front first: each heading as an index
(0 right, 1 down, 2 left, 3 up), space-separated, no trailing newline.

Decisions:
    * The IP starts top-left moving right.
    * Clockwise is right, down, left, up.
    * The grid is padded to the longest line, and leaving it halts.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from esolangs.languages.arrowqueue.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput

# (d_row, d_col) per heading, in the clockwise order right, down, left, up.
DELTA = [(0, 1), (1, 0), (0, -1), (-1, 0)]

#: ``(row, col, d, queue, done)``: an immutable value, rebound per step.
#: ``done`` is state because ``+`` on an empty queue stops the run with the
#: IP still inside the grid; it stays out of ``snapshot``.  The grid is a
#: parameter, not a field, so the cycle detector stores no constants.
type _State = tuple[int, int, int, tuple[int, ...], bool]


def _tick(
    row: int,
    col: int,
    d: int,
    front: int | None,
    grid: Sequence[str],
    width: int,
) -> tuple[int, int, int, bool, str]:
    """Move one cell, retaining the pointer on an empty pop or off-grid halt."""
    height = len(grid)
    if not (0 <= row < height and 0 <= col < width):
        return row, col, d, True, ""
    cell = grid[row][col]
    if cell == "+" and front is None:
        return row, col, d, True, ""
    if cell == "*":
        d = (d + 1) % 4
    elif cell == "+" and front is not None:
        d = front
    dr, dc = DELTA[d]
    row, col = row + dr, col + dc
    return row, col, d, not (0 <= row < height and 0 <= col < width), cell


def _advance(state: _State, grid: Sequence[str], width: int) -> _State:
    """Apply one step to an immutable proof state."""
    row, col, d, queue, _done = state
    heading = d
    row, col, d, done, cell = _tick(
        row, col, d, queue[0] if queue else None, grid, width
    )
    if cell == "~":
        queue = (*queue, heading)
    elif cell == "+":
        queue = queue[1:]
    return row, col, d, queue, done


_WORKSPACE_MODEL = WorkspaceModel(
    "arrowqueue-v2",
    ("row", "column", "direction", "queue", "stopped", "dumped", "input_cursor"),
)


class _GridImage(NamedTuple):
    rows: tuple[str, ...]
    width: int


def _prepare_grid(code: list[str]) -> _GridImage:
    width = max(map(len, code), default=0)
    return _GridImage(tuple(line.ljust(width) for line in code), width)


class _Machine:
    """An ArrowQueue run with an immutable public state view.

    :meth:`snapshot` is position, heading and queue; the queue stays bounded
    on the rings that sustain, so a repeat proves the loop.
    """

    #: The queue is dumped on the step *after* the halt; a caller who stops
    #: at ``halted`` holds no output.
    completion = CAPABILITIES.completion

    def __init__(self, code: list[str] | _GridImage, io: IO | None = None) -> None:
        """Pad ``code`` to a rectangle and reset the machine to the corner.

        ``io`` defaults to a fresh :class:`IO` for step-only callers.
        """
        self.io = io if io is not None else IO()
        self.grid, self.width = (
            code if isinstance(code, _GridImage) else _prepare_grid(code)
        )
        # An empty program has nowhere to start, so it is stopped already.
        self._row = self._col = self._d = 0
        self._queue: deque[int] = deque()
        self._done = not self.grid
        # Out of ``_State``: the dump is the shell's, and ``snapshot`` must
        # keep hashing the four live fields it always has.
        self._dumped = False
        self._writer = _BufferedOutput()

    # Views on the state.

    @property
    def state(self) -> _State:
        return self._row, self._col, self._d, tuple(self._queue), self._done

    @state.setter
    def state(self, state: _State) -> None:
        self._row, self._col, self._d, queue, self._done = state
        self._queue = deque(queue)

    @property
    def row(self) -> int:
        return self._row

    @property
    def col(self) -> int:
        return self._col

    @property
    def d(self) -> int:
        return self._d

    @property
    def queue(self) -> tuple[int, ...]:
        return tuple(self._queue)

    def place(self, row: int, col: int) -> None:
        """Move the IP to ``(row, col)`` without running a step.

        Including outside the grid, which the entry bounds check handles.
        """
        self._row, self._col = row, col

    @property
    def halted(self) -> bool:
        """Whether the IP has left the grid or halted on an empty pop."""
        return self._done

    @property
    def dumped(self) -> bool:
        """Whether the end-of-run queue dump has already been printed."""
        return self._dumped

    # VM view: ip is (row, col, heading), the queue the store.

    #: ``ip`` is (row, col, heading) in the program rectangle.
    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...]:
        """The current instruction position."""
        return self._row, self._col, self._d

    @property
    def stack(self) -> list[object]:
        """The stack."""
        return list(self._queue)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            row=self._row,
            column=self._col,
            direction=self._d,
            queue=self.queue,
            stopped=self.halted,
            dumped=(
                self.dumped
                if not accepted
                else WorkspaceVariant("pending_output", (accepted,))
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # Four live fields; ``done`` stays out.
        row, col, d, queue, _done = self.state
        boundary = (row, col, d, queue)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one grid cell, or dump the queue on the post-halt step.

        ``dumped`` keeps it to one dump, as other dumps do.
        """
        if self._done:
            if not self.dumped:
                text = " ".join(map(str, self.queue))
                if isinstance(self.io, ScriptedIO):
                    self._writer.write(self.io, text)
                else:
                    self.io.print_str(text)
                self._dumped = True
            return
        heading = self._d
        queue = self._queue
        self._row, self._col, self._d, self._done, cell = _tick(
            self._row,
            self._col,
            heading,
            queue[0] if queue else None,
            self.grid,
            self.width,
        )
        if cell == "~":
            queue.append(heading)
        elif cell == "+":
            queue.popleft()


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the prepared grid and allocate state per invocation."""
    if not isinstance(source, list):
        raise TypeError("arrowqueue machines require source lines")
    if options:
        raise TypeError("arrowqueue machines accept no runtime options")

    image = _prepare_grid(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: list[str] | _GridImage, io: IO) -> CompletionReport:
    """Run an ArrowQueue program and print the queue when it halts.

    The dump follows the interpreter-only convention: the queued headings as
    :data:`DELTA` indices (0 right, 1 down, 2 left, 3 up), space-separated,
    no trailing newline -- the repo's spelling, not the spec's.  An
    empty-pop halt dumps nothing; a walk off the grid dumps what is loaded.
    The dump is :meth:`_Machine.step`'s post-halt step.
    """
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO) -> None:
    """Run an ArrowQueue program and print the queue when it halts.

    The dump follows the interpreter-only convention: the queued headings as
    :data:`DELTA` indices (0 right, 1 down, 2 left, 3 up), space-separated,
    no trailing newline -- the repo's spelling, not the spec's.  An
    empty-pop halt dumps nothing; a walk off the grid dumps what is loaded.
    The dump is :meth:`_Machine.step`'s post-halt step.
    """
    _execute(code, io)


if __name__ == "__main__":
    script_main(run, shape="strip", loader=native_text_source)
