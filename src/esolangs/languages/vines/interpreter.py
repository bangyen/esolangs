r"""Interpreter for Vines.

AeroPurple's two-dimensional vine language (wiki rev. 203360).  Hexadecimal
seeds sown on the last line grow upward through path characters, one row a
step and all in lockstep, each carrying a 4-bit value and a memory-cell
pointer.  When every vine has stopped, a generation ends; the next one
regrows them from the seeds over the same memory plane.

Syntax and execution:
    Points sit on the lines between rows; a character in column ``c``
    touches points ``c`` (its left side) and ``c + 1``.  A vine at point
    ``x`` enters every character of the row above that starts there: ``|``
    in column ``x`` (leaving at ``x``), ``/`` in column ``x`` (leaving at
    ``x + 1``), ``\`` in column ``x - 1`` (leaving at ``x - 1``).  ``o O *
    @`` go the way the vine was going (straight after a seed or a merge);
    buds ``b d q`` only straight.  A ``/`` straight after ``\`` or the
    reverse is a crease and stops the vine.  Several characters taking one
    vine branch it; vines leaving at one point merge into their NOR, with
    the leftmost one's pointer.  A vine with no character to enter stops.

Commands:
    ``o O``  NOT.                     ``<`` left of a path char: shift left.
    ``b d``  pointer +1/-1, wrapping. ``>`` right of one: shift right.
    ``q``    pointer to 0.            ``*`` read the cell (``F`` without memory).
    ``@``    write the cell (nothing without memory).
    ``^``    the vine entering its left side gets the right side's value
             appended to its pointer as a hex digit; the right one ends.

    The first character above a seed is its stem: ``\`` makes the seed a
    digit of the memory size in bytes (two cells each, digits read left to
    right), ``/`` an entanglement seed, ``|`` a plain one.

Input/output:
    No input.  Entanglement seeds compare their digits, paired left to
    right, with a held key's virtual key code; no key is ever held, so they
    become ``0``.  At the halt the memory plane prints on one line,
    ``Memory: 3 4``: one uppercase hexadecimal digit per cell, cell 0
    first, space-separated (``Memory:`` alone for no cells).

Errors:
    ProgramError: a last line holding anything but spaces and ``0-9A-F``, a
        box-drawing character a vine may enter, a ``^`` entered from one
        side only, a path character with a leaf on each side, and an odd
        number of entanglement seeds.

Decisions:
    * The run halts after a generation that ends on the plane it started
      from, whatever it overwrote on the way: the page's only stop is "no
      difference between any following generations", and the same plane
      regrows the same generation forever.
    * ``o O * @`` keep a slanting vine's direction: the page's diagonal NOT
      and bloom connect to the ``/`` above only so.  Two vines entering one
      character act left to right, so the right one's ``@`` stands.
    * Three vines leaving at one point give one joint NOR; the page merges
      two.
    * A blossom ``@`` is "the only way to communicate the information back to
      the user", so the plane printed at the halt is the output; the page's
      screen output is unfinished.  It is the whole state at the halt: the
      vines have stopped and their pointers go with them, and the
      generation count is not state the program can see.  Its label is
      ``Memory``, the head noun of the page's "memory plane".
    * Geometry, merges, leaf sides and ``^`` follow the page's examples, each
      of which runs to its stated value: the gates, the
      NOT forms, branching, the crease, buds, the ``$60`` nudge, the bit
      checks, both equivalence checks and the half adder (carry flag 1).
    * A merged vine continues straight: the equivalence check's ``o`` right
      above ``\/`` fails under either side's direction.
    * The entanglement example's results are key ``$41`` held in all three
      columns, matched digit by digit; its other two headings read as the
      patterns.  A batch run holds no key.
    * The page lists ``┐ └ │ ┌ ┘`` as path characters its interpreter does not
      implement and never says how corners connect; one raises when a
      vine reaches it (either character it could enter), and elsewhere it
      is a comment, as off-path characters are "even if they are path
      characters themselves".
    * A ``^`` nudge past the plane wraps modulo the cell count, as buds do.
    * A character acts before its leaf shifts the value.
    * A trailing blank line is skipped to find the ground line.
    * Source is read as text, one column per character; the reference's
      CP437 byte reading is not reproduced.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
from operator import itemgetter
from typing import Any

from esolangs.languages.vines.lifecycle import CAPABILITIES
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

_HEX = "0123456789ABCDEF"
_STEERED = frozenset("oO*@")
_BUDS = frozenset("bdq")
_BOX = frozenset("┐└│┌┘")

#: A vine: its point, value, pointer and direction (``|``, ``/`` or ``\``).
type _Vine = tuple[int, int, int, str]


def _at(row: str, col: int) -> str:
    return row[col] if 0 <= col < len(row) else " "


class _Image:
    """The rows above the ground, the seeds and the memory size in cells."""

    __slots__ = ("cells", "rows", "seeds")

    def __init__(self, code: str) -> None:
        lines = source_lines(code)
        while lines and not lines[-1].strip():
            lines.pop()
        if not lines:
            raise syntax_error(
                "a Vines program needs a ground line", "sow seeds on the last line"
            )
        ground = lines[-1]
        bad = sorted({ch for ch in ground if ch not in _HEX and ch != " "})
        if bad:
            raise syntax_error(
                f"the ground line holds {''.join(bad)!r}",
                "the last line holds only seeds 0-9A-F and spaces",
            )
        self.rows = tuple(lines[:-1])
        above = self.rows[-1] if self.rows else ""
        digits = []
        entangled = set()
        seeds: list[_Vine] = []
        for col, ch in enumerate(ground):
            if ch == " ":
                continue
            if _at(above, col - 1) == "\\":
                digits.append(ch)
            if _at(above, col) == "/":
                entangled.add(col)
            # No key is held, so an entanglement seed matches no digit.
            seeds.append((col, 0 if col in entangled else _HEX.index(ch), 0, "|"))
        if len(entangled) % 2:
            raise syntax_error(
                "entanglement seeds pair up into key codes",
                "sow an even number of / stems",
            )
        self.seeds = tuple(seeds)
        self.cells = 2 * int("".join(digits), 16) if digits else 0


@lru_cache(maxsize=256)
def _boxed(row: str) -> bool:
    """Whether a row holds a box-drawing character (rows repeat every generation)."""
    return not _BOX.isdisjoint(row)


def _entries(row: str, x: int, way: str) -> list[tuple[int, int, str, str]]:
    """Return (column, exit point, direction, ^ side) for chars a vine enters."""
    out = []
    ch = _at(row, x)
    if ch == "|":
        out.append((x, x, "|", ""))
    elif ch == "/":
        if way != "\\":
            out.append((x, x + 1, "/", ""))
    elif ch == "^":
        out.append((x, x, "|", "L"))
    elif ch in _BUDS:
        if way == "|":
            out.append((x, x, "|", ""))
    elif ch in _STEERED and way != "\\":
        out.append((x, x + (way == "/"), way, ""))
    ch = _at(row, x - 1)
    if ch == "\\":
        if way != "/":
            out.append((x - 1, x - 1, "\\", ""))
    elif ch == "^":
        out.append((x - 1, x - 1, "|", "R"))
    elif ch in _STEERED and way == "\\":
        out.append((x - 1, x - 1, "\\", ""))
    return out


def _act(
    row: str,
    col: int,
    vine: _Vine,
    cells: int,
    writes: Mapping[int, int],
    memory: Mapping[int, int],
) -> tuple[int, int, int | None]:
    """Return a vine's value and pointer past its character, and any write."""
    _, value, pointer, _ = vine
    ch, write = row[col], None
    if ch in "oO":
        value ^= 15
    elif ch == "b" and cells:
        pointer = (pointer + 1) % cells
    elif ch == "d" and cells:
        pointer = (pointer - 1) % cells
    elif ch == "q":
        pointer = 0
    elif ch == "*":
        value = writes.get(pointer, memory.get(pointer, 0)) if cells else 15
    elif ch == "@" and cells:
        write = value
    left, right = _at(row, col - 1) == "<", _at(row, col + 1) == ">"
    if left and right:
        raise syntax_error(
            f"leaves on both sides of column {col} in {row!r}",
            "shift a vine with one leaf a row",
        )
    if left:
        value = (value << 1) & 15
    elif right:
        value >>= 1
    return value, pointer, write


def _merge(arrived: list[tuple[int, int, _Vine]]) -> tuple[_Vine, ...]:
    """Join the vines leaving at one point into their NOR, left pointer kept."""
    arrived.sort(key=lambda item: (item[0], item[1]))
    grown: list[_Vine] = []
    i = 0
    while i < len(arrived):
        j = i + 1
        while j < len(arrived) and arrived[j][0] == arrived[i][0]:
            j += 1
        if j == i + 1:
            grown.append(arrived[i][2])
        else:
            joined = 0
            for _, _, vine in arrived[i:j]:
                joined |= vine[1]
            out, _, pointer, _ = arrived[i][2]
            grown.append((out, ~joined & 15, pointer, "|"))
        i = j
    return tuple(grown)


def _advance(
    vines: tuple[_Vine, ...], row: str, cells: int, memory: Mapping[int, int]
) -> tuple[tuple[_Vine, ...], tuple[tuple[int, int], ...]]:
    """Grow every vine one row; return the vines above it and the writes.

    Pure: ``memory`` is only read.  Characters act left to right, so a read
    sees a write further left in the same row.
    """
    if _boxed(row) and any(_BOX & {_at(row, x), _at(row, x - 1)} for x, *_ in vines):
        raise syntax_error(
            "box-drawing path characters are not implemented on the page",
            "draw vines with | / \\",
        )
    # Vines come in point order, so a stable sort keeps a shared character's
    # left vine first.
    moves = sorted(
        [
            (col, side, (out, v, p, way2))
            for x, v, p, way in vines
            for col, out, way2, side in _entries(row, x, way)
        ],
        key=itemgetter(0),
    )
    writes: dict[int, int] = {}
    arrived: list[tuple[int, int, _Vine]] = []
    nudges: dict[int, dict[str, _Vine]] = {}
    for col, side, vine in moves:
        value, pointer, write = _act(row, col, vine, cells, writes, memory)
        if write is not None:
            writes[pointer] = write
        grown = (vine[0], value, pointer, vine[3])
        if side:
            nudges.setdefault(col, {})[side] = grown
        else:
            arrived.append((grown[0], col, grown))
    for col, sides in nudges.items():
        if len(sides) != 2:
            raise syntax_error(
                f"the ^ in column {col} of {row!r} needs a vine on each side",
                "feed ^ from its left and its right",
            )
        out, value, pointer, way = sides["L"]
        if cells:
            pointer = (pointer * 16 + sides["R"][1]) % cells
        arrived.append((out, col, (out, value, pointer, way)))
    return _merge(arrived), tuple(writes.items())


#: Cells a memory chunk holds: a write rebuilds one chunk and the chunk index,
#: so a captured plane is rebuilt in O(T/64 + 64), not O(T), per changed cell.
_CHUNK = 64

_WORKSPACE_MODEL = WorkspaceModel(
    "vines-v2", ("generation", "row", "vines", "memory", "start", "printed")
)


class _Machine:
    """The generation, the row the vines enter next, and the memory plane."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = _Image(code) if isinstance(code, str) else code
        self.io = io
        self._writer = _BufferedOutput()
        self.cells: dict[int, int] = {}
        self._chunks: dict[int, tuple[int, ...]] = {}
        self._plane: tuple[tuple[int, tuple[int, ...]], ...] = ()
        self.generation = 0
        self.row = len(self.image.rows) - 1
        self.vines = self.image.seeds
        #: The plane this generation started from, which decides the halt.
        self._start: tuple[tuple[int, tuple[int, ...]], ...] = self._plane
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether a generation left the plane unchanged and it printed."""
        return self.printed

    @property
    def ip(self) -> tuple[int, int]:
        """The generation and the row the vines enter next."""
        return self.generation, self.row

    @property
    def memory(self) -> list[int]:
        """The memory plane, cell 0 first."""
        return [self.cells.get(i, 0) for i in range(self.image.cells)]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and storage."""
        return _WORKSPACE_MODEL.capture(
            generation=self.generation,
            row=self.row,
            vines=self.vines,
            memory=self._plane,
            start=self._start,
            printed=self.printed,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable state but the generation count, which only grows."""
        return (
            self.row,
            self.vines,
            self._plane,
            self._start,
            self.printed,
        )

    def step(self) -> None:
        """Grow the vines one row, end the generation, or print at the halt."""
        if self.printed:
            return
        if self.row < 0 or not self.vines:
            if self._plane == self._start:
                dump = " ".join(["Memory:", *(_HEX[v] for v in self.memory)])
                self._writer.write(self.io, dump_text(dump))
                self.printed = True
                return
            self.generation += 1
            self.row = len(self.image.rows) - 1
            self.vines = self.image.seeds
            self._start = self._plane
            return
        self.vines, writes = _advance(
            self.vines, self.image.rows[self.row], self.image.cells, self.cells
        )
        for cell, value in writes:
            if self.cells.get(cell, 0) != value:
                self.cells[cell] = value
                at, offset = divmod(cell, _CHUNK)
                chunk = list(self._chunks.get(at, (0,) * _CHUNK))
                chunk[offset] = value
                if value or any(chunk):
                    self._chunks[at] = tuple(chunk)
                else:  # equal planes must have equal chunks
                    del self._chunks[at]
                self._plane = tuple(sorted(self._chunks.items()))
        self.row -= 1


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "vines")
    image = _Image(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run the program and print the memory plane at the halt."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run the program and print the memory plane at the halt."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
