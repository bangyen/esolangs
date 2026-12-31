"""Interpreter for A Painter Ant.

Syntax and execution:
    An ant on an infinite black grid: ``n``/``e``/``s``/``w`` move onto a
    black cell, ``N``/``E``/``S``/``W`` onto a white one, ``p``/``P`` paint;
    the program loops.  A whole pass is the unit.  Every generated program is
    a pass-stable fixed point (verified to ten passes); a divergent one is
    stepped until Brent's proves it.

Input/output:
    No input.  :func:`run` steps whole passes until the state repeats at a
    pass start, then prints the visited box under ``Grid:``, a row a line,
    the cells space-separated, ``1`` white and ``0`` black, the ant's cell
    bracketed in place, then the instruction pointer::

        Grid:
         0 1 1
         1 1[0]
        Pointer: 0

Errors:
    ProgramError: any character but ``nsew``, ``NSEW``, ``pP`` and
    whitespace (exit 2).

Decisions:
    * The page's snippet that "creates new left and right cells" has no ``P``,
      so it paints nothing; its cell shapes are only in an image.
    * The page has no I/O; the result is the visited bounding box printed once
      the state repeats at a pass start.  The page's state is "an infinite
      grid" whose cells hold "either black or white" and "The ant ... a single
      cursor", so the dump is the grid, the ant's cell bracketed; the page
      draws its cells only in an image, with no symbols, so the cells print as
      they are stored, ``1`` white and ``0`` black.  Every row starts with a
      space, so a bracket in the first column keeps the columns aligned;
      cells outside the box are black.  The instruction pointer follows as
      ``Pointer:`` (67tag's label): it is 0 at every pass start, and the dump
      is the whole state.
    * Whitespace is skipped; any other character outside ``nsewNSEWpP`` is
      refused.
    * An empty (or all-whitespace) program never moves and prints a grid of
      one black cell under the ant.
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, Literal, NamedTuple

from esolangs.languages.a_painter_ant.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive_periodic
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

# ``(dx, dy)``; named so a heading stays distinct from its character.
_Heading = Literal["n", "e", "s", "w"]

_MOVE: dict[_Heading, tuple[int, int]] = {
    "n": (0, -1),
    "e": (1, 0),
    "s": (0, 1),
    "w": (-1, 0),
}

# Derived from _MOVE so validation matches what the move branch looks up.
_INSTRUCTIONS = "".join(h + h.upper() for h in _MOVE) + "pP"

# Decode direction and case together.
_DECODE: dict[str, tuple[int, int, bool]] = {
    c: (*delta, c.isupper()) for h, delta in _MOVE.items() for c in (h, h.upper())
}


#: The shell's grid is borrowed read-only; freezing it per step turned a
#: 0.1s test into 134s on thousand-cell grids. Paint leaves as an effect.
type _Grid = Mapping[tuple[int, int], int]
type _State = tuple[int, int, int]

#: ``(x, y, ip, paint)``, paint = ``(cell, colour)`` or None.  One write
#: per step instead of a grid copy; :meth:`_Machine._restore` applies it.
type _Move = tuple[int, int, int, tuple[tuple[int, int], int] | None]


def _advance(state: _State, grid: _Grid, program: str) -> _Move:
    """Return the position after one instruction, plus any paint it made.

    Pure; the paint comes back as
    ``(cell, colour)`` rather than a rewritten grid (O(grid) per paint made a
    walk O(n**2) over thousands of cells).  A refused move is not an error.
    """
    x, y, ip = state
    command = program[ip]
    ip = (ip + 1) % len(program)
    if command == "p":
        return (x, y, ip, ((x, y), 0))
    if command == "P":
        return (x, y, ip, ((x, y), 1))

    # Only a movement spelling is present in the decoder.
    heading = _DECODE.get(command)
    if heading is None:  # pragma: no cover - _INSTRUCTIONS admits no other
        raise syntax_error(
            f"unknown command {command!r}",
            "use only n/e/s/w or N/E/S/W to move, and p/P to paint",
        )
    dx, dy, white = heading
    if (grid.get((x + dx, y + dy), 0) == 1) == white:
        return (x + dx, y + dy, ip, None)
    return (x, y, ip, None)


_WORKSPACE_MODEL = WorkspaceModel(
    "a-painter-ant-v2", ("grid", "x", "y", "instruction", "extent")
)


class _SourceImage(NamedTuple):
    commands: str


def _prepare_source(code: str) -> _SourceImage:
    commands = "".join(c for c in code if not c.isspace())
    for c in commands:
        if c not in _INSTRUCTIONS:
            raise syntax_error(
                f"unknown instruction {c!r}",
                "use only n/e/s/w or N/E/S/W to move, and p/P to paint",
            )
    return _SourceImage(commands)


class _Machine:
    """Per-run A Painter Ant state.

    ``halted`` is always ``False``, so :func:`esolangs.vm.run_until_halt_or_cycle`
    uses a repeated :meth:`snapshot`; :func:`run` does the same once per pass.
    """

    #: ``halted`` is always False; ``while not vm.halted`` never returns.
    #: :func:`run` stops it with a pass-boundary Brent's detector, then renders.
    self_halts = False

    #: The answer is the render after the walk is proven periodic; use
    #: :func:`esolangs.run` (some languages carry ``self_halts = False`` too).
    completion = CAPABILITIES.completion

    def __init__(
        self,
        code: str | _SourceImage,
        io: IO | None = None,
    ) -> None:
        """Validate ``code`` and reset the machine to the origin.

        ``io`` defaults to a fresh :class:`IO` so the cycle detector can build a
        machine without one.
        """
        self.io = io if io is not None else IO()
        # Only an unfinished write affects replay of the completed pass.
        self._writer = _BufferedOutput()
        self._interrupted = False
        self._dumped = False
        image = code if isinstance(code, _SourceImage) else _prepare_source(code)
        self.prog = image.commands
        self.grid: dict[tuple[int, int], int] = {}
        self._view = MappingProxyType(self.grid)
        # ``snapshot``'s grid, rebuilt only after a paint changes a cell: past
        # pass 1 almost none do, so a per-step snapshot stops costing O(grid).
        self._frozen: frozenset[tuple[tuple[int, int], int]] | None = None
        self.visited: set[tuple[int, int]] = {(0, 0)}
        self._extent: (
            tuple[frozenset[tuple[int, int]], tuple[int, int, int, int]] | None
        ) = None
        self.x = self.y = 0
        self.ip = 0

    @property
    def commands_per_pass(self) -> int:
        """Return the command stride between cycle checkpoints."""
        return len(self.prog)

    @property
    def halted(self) -> bool:
        """The implicit loop never halts; only a repeated state proves a loop."""
        return False

    # VM view: ip is the instruction cursor, memory the cell colours.

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return [v for _, v in sorted(self.grid.items())]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        # Four full scans made repeated accounting captures 4.8x slower.
        if self._extent is None or self._extent[0] != self.visited:
            visited = frozenset(self.visited)
            xs, ys = zip(*visited, strict=True)
            self._extent = visited, (min(xs), max(xs), min(ys), max(ys))
        accepted = self._writer.accepted
        return WorkspaceSnapshot(
            _WORKSPACE_MODEL,
            (
                frozenset(self.grid.items()),
                self.x,
                self.y,
                WorkspaceVariant("pending_output", (self.ip, accepted))
                if accepted
                else self.ip,
                self._extent[1],
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        if self._frozen is None:
            self._frozen = frozenset(self.grid.items())
        state = (self._frozen, self.x, self.y, self.ip)
        accepted = self._writer.accepted
        return (*state, accepted) if accepted else state

    @property
    def _state(self) -> _State:
        """The machine's fields as the value the transition works on."""
        return (self.x, self.y, self.ip)

    def _restore(self, move: _Move) -> None:
        """Write a transition's result back onto the machine's fields.

        The grid is the shell's own dict; the transition only named the cell.
        """
        self.x, self.y, self.ip, paint = move
        if paint is not None:
            cell, colour = paint
            # Guarded: 73.7% of paints are redundant, and only a real change
            # may drop ``snapshot``'s cached grid.  Black is stored, not
            # deleted; ``_glyph`` and ``_advance`` read via ``grid.get(cell, 0)``.
            if self.grid.get(cell) != colour:
                self.grid[cell] = colour
                self._frozen = None
        # Standing on a cell marks it visited.
        self.visited.add((self.x, self.y))

    def interrupt(self) -> None:
        """Mark the run finished, so the next :meth:`step` renders.

        Only sound at a pass boundary (``ip == 0``): mid-pass would draw the ant
        mid-dance.  The halt's stand-in, so the dump sits in ``step`` behind a guard.
        """
        self._interrupted = True

    def step(self) -> None:
        """Execute one instruction, or render once the run is interrupted.

        The transition wraps the cursor modulo the program length; ``dumped`` keeps the
        render to one.  The render branch does not advance, or the picture
        would be one instruction past the boundary.
        """
        if self._interrupted:
            if not self._dumped:
                self._writer.write(self.io, self.render())
                self._dumped = True
            return
        # ``run`` never steps an empty program; this guards direct callers.
        if not self.prog:  # pragma: no cover - run() never steps an empty program
            return
        self._restore(_advance(self._state, self._view, self.prog))

    def render(self) -> str:
        """Render the visited bounding box under ``Grid:``, the ant's cell bracketed.

        ``1``/``0`` for white/black, a space between cells; the brackets take
        the place of the spaces either side of the ant's cell.  Then the
        instruction pointer.
        """
        min_x = min(vx for vx, _ in self.visited)
        max_x = max(vx for vx, _ in self.visited)
        min_y = min(vy for _, vy in self.visited)
        max_y = max(vy for _, vy in self.visited)
        rows = []
        for yy in range(min_y, max_y + 1):
            cells = [
                "1" if self.grid.get((xx, yy), 0) == 1 else "0"
                for xx in range(min_x, max_x + 1)
            ]
            ant = self.x - min_x if yy == self.y else None
            rows.append(_row(cells, ant))
        return dump_text("Grid:", *rows, f"Pointer: {self.ip}")


def _row(cells: list[str], ant: int | None) -> str:
    """One grid row: a space before each cell, the ant's cell bracketed."""
    if ant is None:
        return "".join(" " + cell for cell in cells)
    left = "".join(" " + cell for cell in cells[:ant])
    right = "".join(" " + cell for cell in cells[ant + 1 :])
    return f"{left}[{cells[ant]}]{right[1:]}"


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain prepared source and allocate state per invocation."""
    source = require_text_source(source, options, "a_painter_ant")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _SourceImage, io: IO) -> CompletionReport:
    """Return completion after rendering a repeated pass boundary.

    Once ``snapshot()`` repeats at a pass start every later pass is
    identical.  Boundaries only: a snapshot copies every painted cell
    (per-step comparison turned 0.1s into 134s), the answer is the resting
    cell, and no cycle is lost since the pointer advances by one modulo the
    length.  ``visited`` (excluded from the snapshot) has covered the full
    picture by then.
    """
    machine = _Machine(code, io)
    cycle = drive_periodic(
        machine, machine.commands_per_pass, policy=CAPABILITIES.completion
    )
    return CompletionReport(CAPABILITIES.completion, cycle)


def run(code: str, io: IO) -> None:
    """Render the state once a complete pass repeats."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
