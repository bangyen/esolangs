r"""Interpreter for Back.

Syntax and execution:
    A beam starts top-left heading right and bounces across a grid at right
    angles: ``\`` and ``/`` reflect its direction, ``<`` and ``>`` move the tape
    pointer, ``-`` flips the current bit, ``+`` steps the beam forward when the
    current bit is 0, and ``*`` halts, printing the tape.  The beam wraps both
    axes.  ``+`` skips a cell: a step on a zero bit, then the shared move.

    The machine holds the beam's position and direction, the bit tape and the
    tape pointer, rebound as one state each step, so mutation lives in one
    assignment and every rule about what Back *does* stays in the pure layer.
    ``step()`` executes one cell, setting ``halted`` when the beam reaches a
    ``*`` and printing the tape on the step after that -- the post-halt dump
    the other interpreter-only languages here share; the dump, the one effect,
    is done by ``step`` before it calls the pure transition.

    A program with no ``*`` bounces the beam forever.  The grid is finite, so a
    loop that never grows the tape revisits a snapshot and
    ``esolangs.vm.run_until_halt_or_cycle`` proves it.  A loop that grows it --
    ``>`` past the right end, or ``<`` at the left -- yields a new snapshot every
    lap. Use a run deadline to stop a loop that keeps growing the tape.

Input/output:
    No input.  At ``*`` the whole state is dumped, a line each: the tape,
    space-separated, the cell under the tape head bracketed, then the
    program counter's direction: ``Tape: 0 1 [1]`` and ``Direction: right``
    (``right``, ``down``, ``left`` or ``up``).  See Decisions.

Errors:
    ProgramError: an empty program (no lines, or only blank ones), rejected
    outright so the fuzz suite's empty-program invariant is unaffected.

Decisions:
    * The tape is unbounded both ways: ``<`` at the leftmost cell adds a zero
      cell on the left (the dump prints it).  The spec is silent on the left
      edge, and cells left of the start are allowed.
    * ``*`` prints the state: the wiki says only "Halt the program" and
      defines no output.  The labels are the page's head nouns: the
      "bitwise tape", its head's cell bracketed, and "the direction", named
      as the page names it ("with the direction as right", "down", "left";
      ``up`` is its "vice versa").  The cells print as ``0``/``1``, no
      trailing newline.  The program counter's position is not printed: it
      is on the ``*`` it halted at.  Generated programs end with the head
      on the answer and every other cell 0.
    * Short rows are padded with spaces to a rectangle before the beam wraps,
      so ``>\`` above ``*`` never reaches the ``*`` and never halts.
    * Characters other than ``\/<>-+*`` do nothing.
    * ``\`` swaps right/down and left/up; ``/`` swaps left/down and
      right/up.  The page states only the right/down and left/down pairs
      and "vice versa".
    * An empty program (no lines, or only blank ones) raises ProgramError;
      the page does not say what a beam on no grid does.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, NamedTuple

from esolangs.languages.back.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._focused_tape import Tape, cells, focus, move_left, move_right
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

#: ``(row, col, a, b, tape, cell, done)``: an immutable value, rebound per
#: step.  ``done`` is state because the beam sits *on* the ``*`` and the
#: grid wraps, so no position means "stopped"; it stays out of ``snapshot``
#: (six fields plus input cursor, in the order always returned).  The grid
#: is a parameter, not a field, so the cycle detector stores no constants.
type _State = tuple[int, int, int, int, tuple[int, ...], int, bool]
type _Core = tuple[int, int, int, int, Tape, int, bool]


def _advance_core(state: _Core, code: Sequence[str], size: int) -> _Core:
    """Return the state after one grid cell; pure, takes no ``io``.

    ``*`` only sets ``done``; the caller dumps the tape.  ``+`` moves the
    beam twice -- a step on a zero bit, then the shared move -- so it skips
    rather than jumps.  The shared move wraps both axes, so a program with
    no ``*`` bounces forever instead of leaving the grid.
    """
    row, col, a, b, tape, cell, _done = state
    char = code[row][col]
    if char == "\\":
        a, b = b, a
    elif char == "/":
        a, b = -b, -a
    elif char == "<":
        cell = max(0, cell - 1)
        tape = move_left(tape)
    elif char == ">":
        cell += 1
        tape = move_right(tape)
    elif char == "-":
        tape = tape[0], tape[1] ^ 1, tape[2]
    elif char == "+" and not tape[1]:
        row, col = row + a, col + b
    elif char == "*":
        # Stops in place; the dump is the shell's.
        return (row, col, a, b, tape, cell, True)
    return ((row + a) % len(code), (col + b) % size, a, b, tape, cell, False)


_WORKSPACE_MODEL = WorkspaceModel(
    "back-v2",
    (
        "row",
        "column",
        "direction_row",
        "direction_column",
        "tape",
        "cell",
        "stopped",
        "dumped",
        "input_cursor",
    ),
)


class _GridImage(NamedTuple):
    rows: tuple[str, ...]
    width: int


def _prepare_grid(code: list[str]) -> _GridImage:
    if not code or not any(line.strip() for line in code):
        raise syntax_error(
            "Back program cannot be empty",
            "provide a nonempty grid; * halts immediately",
        )
    width = max(map(len, code))
    return _GridImage(tuple(line.ljust(width) for line in code), width)


class _Machine:
    """Per-run Back state: the beam, the bit tape, and the tape pointer.

    ``step()`` executes one cell, setting ``halted`` when the beam reaches
    a ``*`` and printing the tape on the step after that.  The VM and the
    state-cycle hang detector expose this object.
    """

    #: The tape is dumped on the step *after* the halt; a caller who stops
    #: at ``halted`` holds no output.
    completion = CAPABILITIES.completion

    def __init__(self, code: list[str] | _GridImage, io: IO) -> None:
        """Pad ``code`` to a rectangle and start the beam at the top-left."""
        self.io = io
        self.code, self.size = (
            code if isinstance(code, _GridImage) else _prepare_grid(code)
        )
        # Top-left heading right; (a, b) is (d_row, d_col).
        self._core: _Core = (0, 0, 0, 1, (None, 0, None), 0, False)
        # Not in ``_State``: the dump is the shell's.
        self._dumped = False
        self._writer = _BufferedOutput()

    # Views on the state.

    @property
    def state(self) -> _State:
        row, col, a, b, tape, cell, done = self._core
        return row, col, a, b, cells(tape), cell, done

    @state.setter
    def state(self, state: _State) -> None:
        row, col, a, b, tape, cell, done = state
        self._core = row, col, a, b, focus(tape, cell), cell, done

    @property
    def row(self) -> int:
        return self._core[0]

    @property
    def col(self) -> int:
        return self._core[1]

    @property
    def a(self) -> int:
        return self._core[2]

    @property
    def b(self) -> int:
        return self._core[3]

    @property
    def tape(self) -> tuple[int, ...]:
        return cells(self._core[4])

    @property
    def cell(self) -> int:
        return self._core[5]

    # ``_TapeMachine`` view: ``cell`` aliased to the pointer name; ``ip``
    # carries direction (same square, different heading is a different
    # point).  Back qualifies: ``>`` appends one zero, ``<`` at cell 0
    # prepends one (a period doing so has ``m == 0``, never certified),
    # the code wrap moves the beam not the tape, and ``*`` (the only
    # whole-tape read) halts, so it is never inside a compared period.

    @property
    def ptr(self) -> int:
        """The cell pointer, under the name the growth detector reads."""
        return self._core[5]

    def input_position(self) -> int:
        """Report the input cursor for the growth detector."""
        return self.io.progress()

    @property
    def halted(self) -> bool:
        """Whether the beam has reached a ``*``."""
        return self._core[6]

    @property
    def dumped(self) -> bool:
        """Whether the end-of-run tape dump has already been printed."""
        return self._dumped

    # VM view: ip is (row, col, direction), memory the bit tape.

    #: ``ip`` is (row, col, heading) in the program rectangle; without this
    #: a caller cannot tell it from a call depth or frame stack.
    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...]:
        """The current instruction position."""
        return self._core[:4]

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            row=self._core[0],
            column=self._core[1],
            direction_row=self._core[2],
            direction_column=self._core[3],
            tape=self.tape,
            cell=self._core[5],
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
        # Six live fields plus input cursor; ``done`` stays out.
        row, col, a, b, tape, cell, _done = self.state
        boundary = (row, col, a, b, tape, cell, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one cell, or dump the tape on the post-halt step.

        The dump lives here, not in the transition: the shell owns effects.
        Only ``*`` sets ``halted``, so the halt is the guard and the causing
        character need not be read back off the grid.

        It fires on the step *after* the halt, as in several other languages,
        so a caller driving the machine itself sees the same output as from
        ``run``.  ``dumped`` keeps it to one dump however many times a halted
        machine is stepped.
        """
        if self.halted:
            if not self.dumped:
                text = _dump(self.tape, self.cell, self._core[2], self._core[3])
                if isinstance(self.io, ScriptedIO):
                    self._writer.write(self.io, text)
                else:
                    self.io.print_str(text)
                self._dumped = True
            return
        self._core = _advance_core(self._core, self.code, self.size)


#: The page's names for the program counter's direction, by (row, column) step.
_DIRECTIONS = {(0, 1): "right", (1, 0): "down", (0, -1): "left", (-1, 0): "up"}


def _dump(tape: Sequence[int], cell: int, a: int, b: int) -> str:
    """The tape, the head's cell bracketed, then the direction."""
    shown = [f"[{bit}]" if at == cell else str(bit) for at, bit in enumerate(tape)]
    return dump_text(f"Tape: {' '.join(shown)}", f"Direction: {_DIRECTIONS[a, b]}")


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the prepared grid and allocate state per invocation."""
    if not isinstance(source, list):
        raise TypeError("back machines require source lines")
    if options:
        raise TypeError("back machines accept no runtime options")

    image = _prepare_grid(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: list[str] | _GridImage, io: IO) -> CompletionReport:
    """Run a Back program, printing the tape when it halts."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO) -> None:
    """Run a Back program, printing the tape when it halts."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run, shape="strip", loader=native_text_source)
