"""Interpreter for Clockwise.

Syntax and execution:
    A pointer walks clockwise around a square ring, turning a quarter at
    ``R`` and at ``!`` when the accumulator is zero; ``?`` turns one quarter
    when the accumulator is nonzero.  ``;`` outputs the accumulator parity
    (seven bits per printed byte), ``.`` reads an input bit, ``S`` zeroes.
    The run halts on returning "to the northwesternmost character".

Input/output:
    Input characters, all lines kept, form the initial bit queue, read once
    and then rotated; ``.`` consumes from the queue.  Every seven parity
    bits print one byte.

Errors:
    ProgramError: An empty program, or the pointer walking off the edge.
    InputExhaustedError: ``.`` with no input bits at all (EOF).

Decisions:
    * Each input character pushes its code point in binary, MSB first,
      padded to seven bits; a code point above 127 pushes more than seven.
    * A character other than the eight commands is a nop, like the space.
    * Parity bits short of seven when the run halts are dropped.
    * Ragged rows are padded with spaces to the longest row.
    * An empty program is a ``ProgramError``: there is no northwesternmost
      character to start on.
    * The pointer leaving the grid is a ``ProgramError``: the page names no
      wrap, only the halt at the origin.
    * ``.`` with an empty input queue raises ``InputExhaustedError``: the
      page gives no value for a dequeue from an empty queue.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from esolangs.languages.clockwise.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import (
    WorkspaceModel,
    WorkspaceSnapshot,
    pending_output_cursor,
)
from esolangs.runtime._validate import require_split_source
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput, _input_exhausted
from esolangs.runtime.source_hints import syntax_error

#: How many parity bits make one printed byte.
_BYTE_BITS = 7

#: ``(row, col, r, acc, out, inp)``: position, heading, accumulator,
#: unflushed parity bits, rotating input bits.  The ring closing is not a
#: field: the origin is re-entered only heading left or up, so being there
#: with ``r != 0`` is the end, and ``r == 0`` there is the start.
type _State = tuple[int, int, int, int, tuple[str, ...], tuple[str, ...]]
type _Core = tuple[int, int, int, int, tuple[str, ...], int]

COL = [1, 0, -1, 0]
ROW = [0, 1, 0, -1]


def move(
    row: int,
    col: int,
    r: int,
    code: Sequence[str],
    acc: int,
) -> tuple[int, int, int, str]:
    """Step the pointer one cell, returning position, direction, and the cell."""
    if not 0 <= row < len(code) or not 0 <= col < len(code[row]):
        raise syntax_error(
            "Clockwise ring is not closed",
            (
                "place R turns so the pointer stays within the grid and "
                "returns to the origin"
            ),
        )
    o = code[row][col]
    c = (o == "R") or (o == "?" and acc != 0) or (o == "!" and acc == 0)

    r = (r + c) & 3
    return row + ROW[r], col + COL[r], r, o


# :func:`_advance` is a pure transition over an immutable ``_State`` with no ``io``
# argument; :class:`_Machine` rebinds one state per ``step()`` and flushes the byte.
def _advance(
    state: _Core, code: Sequence[str], bits: tuple[str, ...]
) -> tuple[_Core, int | None]:
    """Return the state after one cell, and any byte that is ready to print.

    The move happens first: a cell's instruction is the one the pointer
    *left*.  A turn cell needs no case: no flush can fire on it, so it
    falls through to the shared flush check.  ``.`` on an empty queue is
    left for the shell to reject.
    """
    row, col, r, acc, out, offset = state
    row, col, r, ins = move(row, col, r, code, acc)

    if ins == "+":
        acc += 1
    elif ins == "-":
        acc -= 1
    elif ins == ".":
        # The queue rotates rather than draining, so a program that reads
        # more than seven bits re-reads them.
        acc = (acc | 1) - 1 + int(bits[offset])
        offset = (offset + 1) % len(bits)
    elif ins == ";":
        out = (*out, str(acc % 2))
    elif ins == "S":
        acc = 0

    # The byte is reported whole rather than left in the state, because the
    # seventh bit is appended by *this* step -- a caller that read ``out``
    # beforehand would miss it, and one that read it afterwards would find
    # it already cleared.
    byte = None
    if len(out) == _BYTE_BITS:
        byte = int("".join(out), 2)
        out = ()
    return (row, col, r, acc, out, offset), byte


_WORKSPACE_MODEL = WorkspaceModel(
    "clockwise-v1",
    (
        "row",
        "column",
        "direction",
        "accumulator",
        "output_bits",
        "input_bits",
        "input_cursor",
    ),
)


class _SourceImage(NamedTuple):
    rows: tuple[str, ...]
    reads_input: bool


def _prepare_source(code: list[str]) -> _SourceImage:
    if not code:
        raise syntax_error(
            "Clockwise program cannot be empty",
            "provide a nonempty ring of cells with R turns at its corners",
        )
    size = max(len(lne) for lne in code)
    rows = tuple(c.ljust(size) for c in code)
    return _SourceImage(rows, any("." in line for line in rows))


class _Machine:
    """Per-run Clockwise state: position, heading, accumulator, pending bits.

    ``halted`` is true once the pointer returns to the origin; the ``0``
    heading arm there is a guard, since :func:`move` refuses ``(0, -1)``.
    """

    def __init__(self, code: list[str] | _SourceImage, io: IO) -> None:
        """Pad ``code`` and read the input bits up front, like :func:`run`."""
        image = code if isinstance(code, _SourceImage) else _prepare_source(code)
        self.io = io
        self._writer = _BufferedOutput()
        self.code = image.rows

        bits: list[str] = []
        if image.reads_input:
            for k in io.input_all():
                bits += format(ord(k), f"0{_BYTE_BITS}b")
        self._bits = tuple(bits)
        self._core: _Core = (0, 0, 0, 0, (), 0)

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return (*self._core[:5], self.inp)

    @state.setter
    def state(self, state: _State) -> None:
        self._bits = state[5]
        self._core = (*state[:5], 0)

    @property
    def row(self) -> int:
        return self._core[0]

    @property
    def col(self) -> int:
        return self._core[1]

    @property
    def r(self) -> int:
        return self._core[2]

    @property
    def acc(self) -> int:
        return self._core[3]

    @property
    def out(self) -> tuple[str, ...]:
        """The parity bits not yet flushed as a byte."""
        return self._core[4]

    @property
    def inp(self) -> tuple[str, ...]:
        """The input bits, which rotate rather than drain."""
        offset = self._core[5]
        return self._bits[offset:] + self._bits[:offset] if offset else self._bits

    @property
    def halted(self) -> bool:
        """Whether the pointer has returned to the origin."""
        row, col, r = self._core[:3]
        return row == col == 0 and r != 0

    # The VM's language-shaped view: 2D ring; ip is the pointer's (row, col, heading),
    # memory the acc.

    #: ``ip`` is a cell of the program's own rectangle: the first two
    #: parts are a row and a column, and the rest is a heading.  Without
    #: this a caller cannot tell the pair from a call depth or a frame
    #: stack, which look identical and mean somewhere else entirely.
    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...]:
        """The current instruction position."""
        row, col, r = self._core[:3]
        return (row, col, r)

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return [self._core[3]]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        cursor = self.io.progress()
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            row=self._core[0],
            column=self._core[1],
            direction=self._core[2],
            accumulator=self._core[3],
            output_bits=self._core[4],
            input_bits=self.inp,
            input_cursor=pending_output_cursor(cursor, accepted),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (*self.state, self.io.progress())
        return self._writer.snapshot(boundary)

    def step(self) -> None:
        """Move the pointer one cell and execute the instruction it left."""
        if self.halted:
            return
        # Bits are read up front, so an empty queue means the program was
        # given none: reading one is exhausted input, which this module
        # documents as EOFError.  The cell about to run is the one the
        # pointer leaves, so the check has to look ahead the same way.
        if not self._bits:
            row, col, r, acc, _out, _offset = self._core
            if move(row, col, r, self.code, acc)[3] == ".":
                # Report the failed bit request against the captured characters.
                _input_exhausted(self.io, 0, self.io.position(), unit="character")
        state, byte = _advance(self._core, self.code, self._bits)
        if byte is not None:
            text = chr(byte)
            io = self.io
            if isinstance(io, ScriptedIO):
                self._writer.write(io, text, first=lambda: io.print_char(text))
            else:
                self._core = state
                io.print_char(text)
                return
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain prepared source and allocate state per invocation."""
    source = require_split_source(source, options, "clockwise")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: list[str] | _SourceImage, io: IO) -> CompletionReport:
    """Run a Clockwise program, reading input bits when the ring reads ``.``."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO) -> None:
    """Run a Clockwise program, reading input bits when the ring reads ``.``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run, shape="strip", loader=native_text_source)
