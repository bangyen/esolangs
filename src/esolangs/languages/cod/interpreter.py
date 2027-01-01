"""Interpreter for COD (esolangs.org revision 195437).

Syntax:
    A grid of waves ``~`` (walls) and water.  ``>`` is a cod (an
    instruction pointer) carrying an unbounded signed integer, starting at
    0; every ``>`` is one cod, and a grid with none halts at once.

Commands:
    ``+`` duplicate, ``-`` remove, ``)``/``(`` increment/decrement,
    ``<`` remove a zero cod, ``_`` send a nonzero cod moving up back down.
    ``---`` touching the left or right edge prints the value and removes the
    cod (elsewhere it is three ``-``); a vertical ``...`` touching the top
    or bottom edge reads a number into the value (elsewhere it is water).

Execution:
    Every tick moves every cod one cell, then runs the command it lands on.
    A cod goes straight when its forward cell is open and its sides are
    waves; when forward is a wave it turns into the one other open cell
    besides the one it came from, or turns around at a dead end, or stays
    put when walled in.  A cod leaves a ``+``, or a ``>`` eastward, in its
    heading, and passes a read dot straight with one side open.  Off the
    grid is open: a cod that swims there raises.

Input/output:
    A read takes one whitespace-delimited decimal integer; each dot a cod
    lands on is one read, so crossing the run horizontally reads once.  A
    print writes the value in decimal with no separator.

Errors:
    ProgramError: an unknown character, or a case the page specifies but
        no example settles (below); raised as ValueError.
    InputExhaustedError: a read with no input left; raised as EOFError.
    ArgumentError: a read given a non-integer token.
    HaltError: a cod swims off the grid.

Decisions:
    * The truth-machine example fixes three moves: a cod passing its read
      dot goes straight past the open dot above it, a ``+`` met with two
      forward branches sends one copy down each (its stated ``1`` loop
      needs both), and a dead end turns a cod around.  So the page's
      branch counts include the way in: a ``+`` with one forward branch
      ("two branches") sends one copy on and one back.  The error example
      fixes a forced turn ("the cod turns to the left") and swimming off
      the grid ("into nothing") as an error.
    * The page leaves these open, and none of its examples reaches them, so
      each raises ProgramError rather than picking a reading: a junction
      with two or more ways out ("random"), straight on included except at
      a read dot with one side open, a ``+`` with no or three forward
      branches ("otherwise random"), and two cods meeting ("cods can move
      freely through everything but waves and other cods" says nothing of
      what a blocked cod does).  A meeting is a cod moving onto a cell
      another cod held, or two cods not split from one ``+`` landing on
      one cell.
    * Rows are padded with ``~`` to the widest, so an edge command must
      touch the padded grid's side.  In a longer run of dashes or dots the
      three touching the edge are the command: nothing stands between them
      and the side.  A cod landing on any of a ``---``'s three dashes
      prints ("one of the side dashes" names none).
    * Every cod moves once per tick, all together; characters outside the
      page's commands raise ProgramError.
    * A read takes one whitespace-delimited decimal integer ("input a
      number"), and prints have no separator.
    * A ``>`` with several open neighbours in the grid heads east, the way
      its glyph points; the advanced infinite-loop example loops either way.
    * Cods act in reading order of their ``>``, and a ``+`` puts its copies in
      its place in the order north, east, south, west; the page orders
      neither, and it shows only when two print or read on one tick.
    * EOF raises: a value is an unbounded integer, so no number could stand
      for "no input".
"""

from collections.abc import Mapping, Sequence
from functools import partial
from typing import Any, Literal, NamedTuple

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.cod.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer

type _Direction = Literal["N", "E", "S", "W"]

_DIRS: dict[_Direction, tuple[int, int]] = {
    "N": (-1, 0),
    "E": (0, 1),
    "S": (1, 0),
    "W": (0, -1),
}
_OPP: dict[_Direction, _Direction] = {"N": "S", "S": "N", "E": "W", "W": "E"}
_LEGAL = frozenset("~ +-)(<_.>")

#: One cod: row, column, heading and value.
type _Cod = tuple[int, int, _Direction, int]
#: Every live cod, in launch-and-split order.
type _State = tuple[_Cod, ...]
#: Where a cod lands: the cell, its heading, and what the cell does -- its
#: character, or ``print``, ``read``, ``off`` or nothing.
type _Landing = tuple[tuple[int, int], _Direction, str]


class _Image(NamedTuple):
    """The fixed grid and its edge commands."""

    grid: tuple[str, ...]
    dashes: frozenset[tuple[int, int]]
    dots: frozenset[tuple[int, int]]
    start: _State


def _program_error(message: str, hint: str) -> ProgramError:
    error = ProgramError(message)
    error.add_note(f"hint: {hint}")
    return error


def _unsettled(message: str) -> ProgramError:
    return _program_error(
        message, "the page leaves this case open; route cods so it cannot arise"
    )


def _runs(line: str, ch: str, end: int) -> set[int]:
    """Indices of the three ``ch`` touching 0 and the three touching ``end``."""
    cells: set[int] = set()
    if line.startswith(ch * 3):
        cells.update(range(3))
    if line.endswith(ch * 3):
        cells.update(range(end - 3, end))
    return cells


def _inside(grid: Sequence[str], r: int, c: int) -> bool:
    return 0 <= r < len(grid) and 0 <= c < len(grid[0])


def _water(grid: Sequence[str], r: int, c: int) -> bool:
    """Whether a cod can swim into ``(r, c)``; off the grid counts."""
    return (
        # Inlined _inside: every move asks this three times.
        not (0 <= r < len(grid) and 0 <= c < len(grid[0])) or grid[r][c] != "~"
    )


def _ways(
    grid: Sequence[str], r: int, c: int, exclude: _Direction | None = None
) -> list[_Direction]:
    return [
        d
        for d, (dr, dc) in _DIRS.items()
        if d != exclude and _water(grid, r + dr, c + dc)
    ]


def _parse(code: str) -> _Image:
    rows = source_lines(code)
    while rows and not rows[-1]:
        rows.pop()
    width = max(map(len, rows), default=0)
    grid = tuple(row.ljust(width, "~") for row in rows)
    for row in grid:
        for ch in row:
            if ch not in _LEGAL:
                raise _program_error(
                    f"unknown COD character {ch!r}",
                    "use only ~, space, +, -, ), (, <, _, ., and >",
                )
    dashes = frozenset(
        (r, c) for r, row in enumerate(grid) for c in _runs(row, "-", width)
    )
    columns = ["".join(row[c] for row in grid) for c in range(width)]
    dots = frozenset(
        (r, c) for c, col in enumerate(columns) for r in _runs(col, ".", len(grid))
    )
    start: list[_Cod] = []
    for r, row in enumerate(grid):
        for c, ch in enumerate(row):
            if ch == ">":
                ways = [
                    d
                    for d in _ways(grid, r, c)
                    if _inside(grid, r + _DIRS[d][0], c + _DIRS[d][1])
                ]
                if len(ways) > 1 and "E" not in ways:
                    raise _unsettled(f"the cod at {(r, c)} has several ways to start")
                heading: _Direction = ways[0] if len(ways) == 1 else "E"
                start.append((r, c, heading, 0))
    return _Image(grid, dashes, dots, tuple(start))


def _move(image: _Image, cod: _Cod) -> tuple[int, int, _Direction]:
    """Return where ``cod`` swims this tick and its heading there."""
    grid = image.grid
    r, c, d, _ = cod
    dr, dc = _DIRS[d]
    if 0 < r < len(grid) - 1 and 0 < c < len(grid[0]) - 1:
        # Away from the edge no neighbour needs a bounds check.
        ahead = grid[r + dr][c + dc] != "~"
        if ahead and grid[r + dc][c + dr] == "~" == grid[r - dc][c - dr]:
            return r + dr, c + dc, d
    else:
        ahead = _water(grid, r + dr, c + dc)
    if ahead and (grid[r][c] == "+" or (grid[r][c] == ">" and d == "E")):
        return r + dr, c + dc, d
    if ahead:
        sides = _water(grid, r + dc, c + dr) + _water(grid, r - dc, c - dr)
        if sides > ((r, c) in image.dots):
            raise _unsettled(f"a cod passes {(r, c)} with {sides} open sides")
        md = d
    else:
        alts = _ways(grid, r, c, exclude=_OPP[d])
        if len(alts) > 1:
            raise _unsettled(f"a cod at {(r, c)} has {len(alts)} ways to turn")
        if alts:
            md = alts[0]
        elif _water(grid, r - dr, c - dc):
            md = _OPP[d]
        else:
            return r, c, d
    return r + _DIRS[md][0], c + _DIRS[md][1], md


def _land(image: _Image, cod: _Cod) -> _Landing:
    """Return where ``cod`` lands this tick; its value plays no part."""
    r, c, d = _move(image, cod)
    cell = (r, c)
    if not _inside(image.grid, r, c):
        return cell, d, "off"
    if cell in image.dashes:
        return cell, d, "print"
    if cell in image.dots:
        return cell, d, "read"
    ch = image.grid[r][c]
    return cell, d, ch if ch in ")(-<_+" else ""


def _advance(
    state: _State,
    image: _Image,
    reads: Sequence[int],
    landings: Sequence[_Landing] | None = None,
) -> tuple[_State, tuple[int, ...]]:
    """Return the cods after one tick and the values printed, in cod order.

    Pure: the tick's reads arrive in ``reads``, one per cod landing on a
    dot, in cod order.  ``landings`` are the cods' landings, if known.
    """
    if landings is None:
        landings = [_land(image, cod) for cod in state]
    held = {(r, c) for r, c, _, _ in state}
    cells = [cell for cell, _, _ in landings]
    crowded = len({*cells}) < len(cells) or not held.isdisjoint(cells)
    landed: dict[tuple[int, int], int] = {}
    out: list[int] = []
    nxt: list[_Cod] = []
    feed = iter(reads)
    for index, (cod, (cell, d, ch)) in enumerate(zip(state, landings, strict=True)):
        if crowded and (
            (cell != cod[:2] and cell in held)
            or landed.setdefault(cell, index) != index
        ):
            raise _unsettled(f"two cods meet at {cell}")
        r, c = cell
        v = cod[3]
        if not ch:
            nxt.append((r, c, d, v))
            continue
        if ch == "off":
            raise HaltError(f"a cod swam off the grid at {cell}")
        if ch == "print":
            out.append(v)
            continue
        if ch == "read":
            nxt.append((r, c, d, next(feed)))
            continue
        if ch == ")":
            v += 1
        elif ch == "(":
            v -= 1
        elif ch == "-" or (ch == "<" and v == 0):
            continue
        elif ch == "_" and d == "N" and v:
            nxt.append((r, c, "S", v))
            continue
        elif ch == "+":
            ways = _ways(image.grid, r, c, exclude=_OPP[d])
            if len(ways) == 1:
                # Two branches counting the way in: one copy goes back.
                ways = [w for w in _DIRS if w in (ways[0], _OPP[d])]
            if len(ways) != 2:
                raise _unsettled(f"the + at {(r, c)} has {len(ways)} forward branches")
            nxt.extend((r, c, w, v) for w in ways)
            continue
        nxt.append((r, c, d, v))
    return tuple(nxt), tuple(out)


_WORKSPACE_MODEL = WorkspaceModel("cod-v1", ("cods", "input_cursor"))


class _Machine:
    """The live cods over a fixed grid."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = code if isinstance(code, _Image) else _parse(code)
        self.io = io
        self._writer = _BufferedOutput()
        self.state: _State = self.image.start
        # The grid is fixed and cods follow each other: a random n=8 row
        # visits each cell and heading twice, an n=11 row 3.4 times.
        self._landings: dict[tuple[int, int, _Direction], _Landing] = {}

    @property
    def halted(self) -> bool:
        return not self.state

    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...]:
        """Every live cod's row, column and heading index, flattened."""
        order = list(_DIRS)
        return tuple(
            x for r, c, d, _ in sorted(self.state) for x in (r, c, order.index(d))
        )

    @property
    def memory(self) -> list[int]:
        """Each live cod's value."""
        return [cod[3] for cod in self.state]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        return _WORKSPACE_MODEL.capture(
            cods=tuple(sorted(self.state)), input_cursor=self.io.progress()
        )

    def snapshot(self) -> tuple[object, ...]:
        return (tuple(sorted(self.state)), self.io.progress())

    def step(self) -> None:
        if self.halted:
            return
        known = self._landings
        landings = []
        for cod in self.state:
            place = cod[:3]
            if place not in known:
                known[place] = _land(self.image, cod)
            landings.append(known[place])
        reads = [self.io.input_num() for _, _, ch in landings if ch == "read"]
        self.state, out = _advance(self.state, self.image, reads, landings)
        for value in out:
            self._writer.write(
                self.io, format_integer(value), first=partial(self.io.print_num, value)
            )


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse the grid once and build fresh cods for each run."""
    source = require_text_source(source, options, "cod")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a COD program until no cod remains."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a COD program until no cod remains."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
