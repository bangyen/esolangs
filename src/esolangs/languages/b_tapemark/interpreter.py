"""Functional interpreter for B-tapemark.

Syntax and execution:
    B-tapemark has two unbounded sparse grids, one direction shared by their
    position markers, and commands that can swap which grid is executing.  Quoted
    comments and the unique direction marker become blank cells when loaded.
    Every character but a row break occupies a column.

Input/output:
    ``-`` on a blank data cell reads one symbol.  Input symbols are
    consecutive Unicode characters, including newlines; the spec does not
    define their encoding or framing.

Errors:
    ProgramError: an invalid source symbol outside quotes (as the wiki
    requires), a missing or repeated start marker, an unmatched quote.
    InputExhaustedError: ``-`` on a blank data cell at EOF, following the
    package convention.
    ArgumentError: A ``swap_marker`` setting other than ``"new"`` or
        ``"old"``.

Decisions:
    * The ``swap_marker`` dialect names which grid's marker takes the
      step after a swap, where the wiki says only "the position
      marker": ``"new"`` (the default) moves the new first grid's
      marker, ``"old"`` the marker of the grid that executed the
      symbol.  The wiki and its revision history do not settle which,
      so both are registered and the generator builds for the chosen
      one; a program built for one dialect is not claimed under the
      other (the default dialect's n=2 ``0110`` hangs on every row
      under ``"old"``; 2026-10-30).
    * An input symbol that is no command runs as a blank once a swap puts it
      on the first grid: the wiki rejects other symbols only "when the
      program is loaded".
    * Rows break at LF, CRLF or a lone CR; the page names no line ending.
    * A quoted comment may span rows: the open quote carries across breaks.
    * Exactly one start marker (``^v<>``) outside quotes is required; none
      or two raise ProgramError, as the page names only "The starting
      position and direction".
    * An unclosed quote raises ProgramError rather than running to the end
      of the source as a comment.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterator, Mapping
from dataclasses import dataclass
from functools import lru_cache, partial
from typing import Any

from esolangs.languages.b_tapemark.dialect import validate_swap_marker
from esolangs.languages.b_tapemark.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._snapshot import SnapshotCodec
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

type _Point = tuple[int, int]


class _Pages(Mapping[_Point, str]):
    """Two-level sparse 16-by-16 tiles grouped by 256-by-256 blocks."""

    __slots__ = ("_blocks", "size")

    def __init__(
        self, blocks: dict[_Point, dict[_Point, dict[_Point, str]]], size: int
    ) -> None:
        self._blocks = blocks
        self.size = size

    @classmethod
    def from_cells(cls, cells: dict[_Point, str]) -> _Pages:
        blocks: dict[_Point, dict[_Point, dict[_Point, str]]] = {}
        for point, char in cells.items():
            x, y = point
            block = blocks.setdefault((x >> 8, y >> 8), {})
            page = block.setdefault((x >> 4, y >> 4), {})
            page[point] = char
        return cls(blocks, len(cells))

    def __len__(self) -> int:
        return self.size

    def __iter__(self) -> Iterator[_Point]:
        for block in self._blocks.values():
            for page in block.values():
                yield from page

    def __getitem__(self, point: _Point) -> str:
        x, y = point
        return self._blocks[x >> 8, y >> 8][x >> 4, y >> 4][point]

    def get(self, point: _Point, default: Any = None) -> Any:
        x, y = point
        block = self._blocks.get((x >> 8, y >> 8))
        if block is None:
            return default
        page = block.get((x >> 4, y >> 4))
        if page is None:
            return default
        return page.get(point, default)

    def marked(self, point: _Point, char: str) -> _Pages:
        x, y = point
        bkey = (x >> 8, y >> 8)
        tkey = (x >> 4, y >> 4)
        blocks = self._blocks.copy()
        old_block = blocks.get(bkey)
        block = {} if old_block is None else old_block.copy()
        old_page = block.get(tkey)
        page = {} if old_page is None else old_page.copy()
        previous = len(page)
        if char == " ":
            del page[point]
        else:
            page[point] = char
        if page:
            block[tkey] = page
        else:
            block.pop(tkey, None)
        if block:
            blocks[bkey] = block
        else:
            blocks.pop(bkey, None)
        return _Pages(blocks, self.size + len(page) - previous)


class _Grid:
    """Immutable marks, promoting a growing grid to tiles on write."""

    __slots__ = ("_cells", "_digest")

    #: Workspace sampling counts a grid once a run: each write's new grids
    #: tuple re-walked the unchanged program grid, 99% of an n = 8 check.
    snapshot_immutable = True

    def __init__(self, cells: dict[_Point, str] | _Pages) -> None:
        """Take ownership of ``cells``; callers must not keep a reference."""
        self._cells = cells
        self._digest: int | None = None

    def snapshot_items(self) -> frozenset[tuple[_Point, str]]:
        """Project marks for transport without exposing the owned dictionary."""
        return frozenset(self._cells.items())

    def at(self, point: tuple[int, int]) -> str:
        """Return the symbol at ``point``, or a blank where there is none."""
        return self._cells.get(point, " ")

    def marked(self, point: tuple[int, int], char: str) -> _Grid:
        """Return this grid with ``char`` at ``point``.

        A blank erases, which is what keeps a grid's size the count of its
        marks rather than of every cell ever written.
        """
        if self.at(point) == char:
            return self
        if isinstance(self._cells, _Pages):
            return _Grid(self._cells.marked(point, char))
        if len(self._cells) >= 64:
            return _Grid(_Pages.from_cells(self._cells).marked(point, char))
        cells = self._cells.copy()
        if char == " ":
            cells.pop(point, None)
        else:
            cells[point] = char
        return _Grid(cells)

    def __eq__(self, other: object) -> bool:
        """Grids are equal when they carry the same marks."""
        if not isinstance(other, _Grid):
            return NotImplemented
        return self._cells == other._cells

    def __hash__(self) -> int:
        """Hash the marks, computed once.

        The cycle detector compares snapshots rather than hashing them, so
        this is for callers that want a grid in a set; it is memoized
        because a grid never changes after it is built.
        """
        if self._digest is None:
            self._digest = hash(frozenset(self._cells.items()))
        return self._digest


type _Grids = tuple[_Grid, _Grid]

_DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
_MIRRORS = {
    "\\": (1, 0, 3, 2),
    "/": (3, 2, 1, 0),
}
_COMMANDS = frozenset(" \\/!+-*|?%")
_STARTS = ">v<^"


@dataclass(frozen=True)
class _State:
    """One immutable B-tapemark machine state."""

    program: int
    positions: tuple[_Point, _Point]
    direction: int
    grids: _Grids
    halted: bool = False
    swap_marker: str = "new"


def _move(point: _Point, direction: int) -> _Point:
    """Return the adjacent point in ``direction``."""
    dx, dy = _DIRECTIONS[direction]
    return point[0] + dx, point[1] + dy


def _load(source: str, swap_marker: str = "new") -> _State:
    """Validate and load ``source`` into an initial immutable state."""
    cells: dict[tuple[int, int], str] = {}
    starts: list[tuple[_Point, int]] = []
    quoted = False
    for y, line in enumerate(
        source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ):
        for x, char in enumerate(line):
            if char == '"':
                quoted = not quoted
            elif quoted:
                continue
            elif char in _STARTS:
                starts.append(((x, y), _STARTS.index(char)))
            elif char in _COMMANDS or "0" <= char <= "9" or "A" <= char <= "Z":
                if char != " ":
                    cells[x, y] = char
            else:
                raise syntax_error(
                    f"invalid B-tapemark symbol: {char!r}",
                    (
                        "use B-tapemark commands, digits or uppercase letters; put "
                        "comments inside double quotes"
                    ),
                )
    if quoted:
        raise syntax_error(
            "unmatched quote in B-tapemark program",
            "close each double-quoted comment with another double quote",
        )
    if len(starts) != 1:
        raise syntax_error(
            "B-tapemark program needs exactly one start marker",
            "keep exactly one direction start marker outside comments",
        )
    point, direction = starts[0]
    return _State(
        0,
        (point, point),
        direction,
        (_Grid(cells), _Grid({})),
        swap_marker=validate_swap_marker(swap_marker),
    )


def _advance(
    state: _State, input_symbol: str | None = None
) -> tuple[_State, str | None]:
    """Return the next state and optional output without mutating ``state``."""
    if state.halted:
        return state, None

    program = state.program
    data = 1 - program
    positions = state.positions
    direction = state.direction
    grids = state.grids
    command = grids[program].at(positions[program])
    data_symbol = grids[data].at(positions[data])
    output = None

    if command == "!":
        return (
            _State(
                program,
                positions,
                direction,
                grids,
                halted=True,
                swap_marker=state.swap_marker,
            ),
            None,
        )
    if command in _MIRRORS:
        direction = _MIRRORS[command][direction]
    elif command == "+":
        output = data_symbol
    elif command == "-" and data_symbol == " ":
        if input_symbol is None:
            raise syntax_error(
                "input symbol required for '-' command",
                "supply a character of input before executing -",
            )
        changed = grids[data].marked(positions[data], input_symbol)
        grids = (grids[0], changed) if data else (changed, grids[1])
    elif command == "*":
        skipped = _move(positions[program], direction)
        positions = (skipped, positions[1]) if program == 0 else (positions[0], skipped)
        if data_symbol == " ":
            copied = grids[program].at(skipped)
            changed = grids[data].marked(positions[data], copied)
            grids = (grids[0], changed) if data else (changed, grids[1])
    elif command == "|":
        moved = _move(positions[data], direction)
        positions = (positions[0], moved) if data else (moved, positions[1])
    elif (command == "?" and data_symbol == " ") or (
        command == "%" and data_symbol != " "
    ):
        program = data
    elif "0" <= command <= "9" or "A" <= command <= "Z":
        if direction % 2 == 0:
            output = command
        elif data_symbol == command:
            program = data

    # A swap hands execution to the other grid; which marker takes the
    # step is the dialect: the new first grid's (``new``) or the grid
    # that executed the symbol (``old``).
    stepped = state.program if state.swap_marker == "old" else program
    moved = _move(positions[stepped], direction)
    positions = (moved, positions[1]) if stepped == 0 else (positions[0], moved)
    return (
        _State(program, positions, direction, grids, swap_marker=state.swap_marker),
        output,
    )


# The n=8 probe spent 99% rewalking unchanged grids; retain only eight views.
@lru_cache(maxsize=8)
def _workspace_grid(grid: _Grid) -> frozenset[tuple[_Point, str]]:
    return frozenset(grid._cells.items())  # noqa: SLF001 - owned logical marks


_WORKSPACE_MODEL = WorkspaceModel("b-tapemark-v1", ("configuration", "input_cursor"))


class _Machine:
    """B-tapemark state exposed through the VM protocol."""

    ip_shape = "grid"

    def __init__(
        self, source: str | _State, io: IO, *, swap_marker: str = "new"
    ) -> None:
        self.state = _load(source, swap_marker) if isinstance(source, str) else source
        self.io = io
        self._writer = _BufferedOutput()

    @property
    def halted(self) -> bool:
        return self.state.halted

    @property
    def ip(self) -> tuple[int, ...]:
        return self.state.positions[self.state.program]

    @property
    def memory(self) -> list[object]:
        return [self.state.grids, self.state.positions, self.state.program]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        s = self.state
        grids = tuple(_workspace_grid(grid) for grid in s.grids)
        configuration = (s.program, s.positions, s.direction, grids, s.halted)
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            configuration=(
                WorkspaceVariant("pending_output", (*configuration, accepted))
                if accepted
                else configuration
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        boundary = (self.state, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        if self.halted:
            return
        program = self.state.program
        data = 1 - program
        command = self.state.grids[program].at(self.state.positions[program])
        needs_input = (
            command == "-"
            and self.state.grids[data].at(self.state.positions[data]) == " "
        )
        symbol = chr(self.io.input_char()) if needs_input else None
        state, output = _advance(self.state, symbol)
        if output is not None:
            self._writer.write(
                self.io, output, first=partial(self.io.print_char, output)
            )
        self.state = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Share the initial grids while each run owns its transitions."""
    if not isinstance(source, str):
        raise TypeError("b_tapemark machines require text source")
    if options.keys() - {"swap_marker"}:
        raise TypeError("b_tapemark machines accept only the swap_marker option")
    initial = _load(source, swap_marker=options.get("swap_marker", "new"))

    def build(io: IO) -> _Machine:
        return _Machine(initial, io)

    return RuntimePlan(build, lambda io: _execute(initial, io))


def _execute(
    source: str | _State, io: IO, *, swap_marker: str = "new"
) -> CompletionReport:
    """Run a B-tapemark program until ``!`` executes."""
    machine = _Machine(source, io, swap_marker=swap_marker)
    return drive(machine, policy=CAPABILITIES.completion)


def run(source: str, io: IO, *, swap_marker: str = "new") -> None:
    """Run a B-tapemark program until ``!`` executes."""
    _execute(source, io, swap_marker=swap_marker)


SNAPSHOT_RECORDS = (_State,)


def _grid_restore(payload: Hashable) -> _Grid:
    if not isinstance(payload, frozenset) or any(
        not isinstance(item, tuple)
        or len(item) != 2
        or not isinstance(item[0], tuple)
        or len(item[0]) != 2
        or any(type(index) is not int for index in item[0])
        or not isinstance(item[1], str)
        or len(item[1]) != 1
        for item in payload
    ):
        raise TypeError("invalid grid snapshot")
    return _Grid(dict(payload))


SNAPSHOT_CODECS = (SnapshotCodec(_Grid, _Grid.snapshot_items, _grid_restore),)


if __name__ == "__main__":
    script_main(run)
