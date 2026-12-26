r"""Interpreter for Circlefuck.

Syntax and execution:
    The tape is the program: cells wrap, ``+``/``-`` adjust, ``,`` reads,
    ``.`` prints, ``[``/``]`` jump to matching brackets, ``@`` halts,
    ``{``/``}`` insert and remove cells.  An unmatched taken bracket suspends
    forever.

Input/output:
    ``,`` reads one byte; at EOF it is a no-op.

Errors:
    ProgramError: An empty program, or an invalid escape: a trailing or
    unknown ``\`` escape, a ``\o`` or ``\x`` without its three octal or two
    hex digits, or three decimal digits past 255.
    HaltError: ``}`` deleting the last cell.

Decisions:
    * Three digits past 255 (``\256``) are a malformed ``\NNN`` ("between
      000 and 255"), not ``\2`` then ``56``: the page does not say which.
    * Brackets match around the ring: the search counts nesting past the
      tape's end and wraps, and a bracket is unmatched only when the walk
      returns to it.
    * ``,`` stores the character's code point mod 256; the page says "one
      byte" but input arrives as characters.
    * ``.`` prints ``chr(cell)``, so 128 to 255 print as Latin-1 (the page
      says "the ascii char").
    * A program whose every character is ignored (whitespace, other
      non-printables) decodes to no cells and is refused as empty.
    * ``}`` on a one-cell tape raises ``HaltError``: the page does not say
      what deleting the last cell leaves.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import suppress
from functools import partial
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.circlefuck.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

#: One instant of a run: ``(ind, ptr, cells, done)`` -- the code cursor, the
#: data pointer, the tape, and whether ``@`` has halted the run.
#:
#: ``done`` is state because halting here is a decision a cell makes -- the
#: pointer reaching an ``@`` -- rather than a position the cursor passes:
#: the tape is circular, so there is no end to run off.
#:
#: ``snapshot`` includes ``done``: executing ``@`` changes only that field.
type _State = tuple[int, int, tuple[int, ...], bool]

#: The one change a cell makes to the tape: ``("set", i, value)`` writes a
#: cell, ``("insert", i, 0)`` grows the tape at ``i``, ``("delete", i, 0)``
#: removes that cell, and ``None`` leaves the tape alone.  Named rather than
#: applied so that recording a write does not copy the tape -- see
#: :func:`_advance`.
type _Edit = tuple[str, int, int] | None

#: What executing one cell did: ``(ind, ptr, done, edit)``.  The cursors are
#: already wrapped against the length the edit produces, so the shell can
#: apply the edit and store the cursors without recomputing anything.
type _Move = tuple[int, int, bool, _Edit]


def parse(code: str) -> list[int]:
    """Decode Circlefuck escapes, rejecting a stray backslash."""
    cells: list[int] = []
    ind = 0
    while ind < len(code):
        char = code[ind]
        if char != "\\":
            if 32 < ord(char) < 127:
                cells.append(ord(char))
            ind += 1
            continue
        ind += 1
        if ind >= len(code):
            raise syntax_error(
                "invalid Circlefuck escape",
                "follow the backslash with an escape such as n, space or x41",
            )
        # ``\''space''`` is the space character, the one whitespace "allowed
        # inside escape sequences"; the word ``space`` is no escape.
        if code[ind] == " ":
            cells.append(32)
            ind += 1
        elif code[ind] in "nrtb":
            cells.append({"n": 10, "r": 13, "t": 9, "b": 8}[code[ind]])
            ind += 1
        elif code[ind] == "\\":
            cells.append(92)
            ind += 1
        elif code[ind] == "o":
            digits = code[ind + 1 : ind + 4]
            if (
                len(digits) != 3
                or any(d not in "01234567" for d in digits)
                or int(digits, 8) > 255
            ):
                raise syntax_error(
                    "invalid Circlefuck escape",
                    "give \\o exactly three octal digits, for example \\o101",
                )
            cells.append(int(digits, 8))
            ind += 4
        elif code[ind] == "x":
            digits = code[ind + 1 : ind + 3]
            if len(digits) != 2 or any(
                d not in "0123456789abcdefABCDEF" for d in digits
            ):
                raise syntax_error(
                    "invalid Circlefuck escape",
                    "give \\x exactly two hex digits, for example \\x41",
                )
            cells.append(int(digits, 16))
            ind += 3
        elif code[ind] in "0123456789":
            digits = code[ind : ind + 3]
            if len(digits) == 3 and all(d in "0123456789" for d in digits):
                if int(digits) > 255:
                    raise syntax_error(
                        "invalid Circlefuck escape",
                        "use a three-digit decimal byte from 000 through 255",
                    )
                cells.append(int(digits))
                ind += 3
            else:
                cells.append(int(code[ind], 16))
                ind += 1
        elif code[ind] in "ABCDEF":
            cells.append(int(code[ind], 16))
            ind += 1
        else:
            raise syntax_error(
                "invalid Circlefuck escape",
                "use a supported escape such as \\n, a backslash-space or \\x41",
            )
    return cells


def find(code: Sequence[int], ind: int, ptr: int) -> int | None:
    """Return the matching bracket for ``ind``.

    Return ``None`` when a taken bracket has no partner on the ring.
    """
    char = chr(code[ind])
    if char == "[":
        if code[ptr]:
            return ind
        mode = 1
    else:
        if not code[ptr]:
            return ind
        mode = -1

    match = mode
    start = ind
    num = len(code)

    while match:
        ind = (ind + mode) % num
        sym = chr(code[ind])
        if ind == start:
            # The walk wraps the ring and comes back, so the bracket with
            # no partner is the one it set out from.
            return None
        if sym == "[":
            match += 1
        elif sym == "]":
            match -= 1
    return ind


# :func:`_advance` is pure and *reports* one cell's edit and cursors, wrapping against
# the length its own edit produces.  :class:`_Machine` applies the edit in place on a
# list: returning a rewritten tape made ``n`` writes O(n**2) (22x slower at 96
# generated characters).  Every observer copies the list.
def _advance(
    cells: Sequence[int], ind: int, ptr: int, byte: int | None = None
) -> _Move:
    """Return what executing one cell does, without doing it.

    Reports a :data:`_Move`: new cursors, whether the run stopped, and the
    one edit.  The edit is applied before the next fetch, so a write onto
    the cursor's cell is read back as the next instruction.  ``{``/``}``
    report the length their edit produces; ``#`` and ``{`` advance an extra
    cell.
    """
    char = chr(cells[ind])
    size = len(cells)
    edit: _Edit = None
    if char == ">":
        ptr = (ptr + 1) % size
    elif char == "<":
        ptr = (ptr - 1) % size
    elif char == "+":
        edit = ("set", ptr, (cells[ptr] + 1) % 256)
    elif char == "-":
        edit = ("set", ptr, (cells[ptr] - 1) % 256)
    elif char == "," and byte is not None:
        # Reduced like ``+`` and ``-`` above: ``input_char`` returns a whole
        # code point, so an input line starting above U+00FF otherwise put
        # that code point into a cell the two arithmetic arms keep in
        # 0..255 -- and left it disagreeing with itself, since the next
        # ``+`` reduced what ``,`` had not.
        edit = ("set", ptr, byte % 256)
    elif char in "[]":
        target = find(cells, ind, ptr)
        if target is None:
            # Circlefuck defines this state as suspended, not a syntax error.
            return (ind, ptr, False, None)
        ind = target
    elif char == "@":
        # The run stops on the ``@`` itself, without wrapping past it.
        return (ind, ptr, True, None)
    elif char == "#":
        ind += 1
    elif char == "{":
        edit = ("insert", ptr, 0)
        size += 1
        ind += ptr <= ind
    elif char == "}":
        edit = ("delete", ptr, 0)
        size -= 1
        ind -= ptr < ind
        ptr %= size
    return ((ind + 1) % size, ptr, False, edit)


_WORKSPACE_MODEL = WorkspaceModel(
    "circlefuck-v1", ("cells", "instruction", "pointer", "input_cursor", "stopped")
)


def _prepare_source(code: str) -> tuple[int, ...]:
    cells = parse(code)
    if not cells:
        raise syntax_error(
            "Circlefuck program cannot be empty",
            "provide at least one program cell; @ halts immediately",
        )
    return tuple(cells)


class _Machine:
    """Per-run Circlefuck state: the tape (which is the program), and pointers.

    ``halted`` is true once the pointer hits ``@``; tape plus pointers
    determine the next step, so a hang is a finite-state cycle.
    """

    eof_is_a_value = True

    def __init__(self, code: str | tuple[int, ...], io: IO) -> None:
        """Parse ``code``; an empty program is malformed."""
        self.io = io
        self._writer = _BufferedOutput()
        # The shell owns the tape as a mutable list: a write is one
        # assignment rather than a rebuilt tuple.  Every observer below
        # copies it, so nothing outside this class can reach the list.
        image = _prepare_source(code) if isinstance(code, str) else code
        self._cells = list(image)
        self._ind = 0
        self._ptr = 0
        self._done = False

    # The language's own names.  Each copies the tape rather than handing
    # out the list the shell mutates, so an observer's view never changes
    # under it and one logical state keeps one spelling.

    @property
    def state(self) -> _State:
        """The machine's fields as an immutable state value."""
        return (self._ind, self._ptr, tuple(self._cells), self._done)

    @property
    def cells(self) -> tuple[int, ...]:
        """The tape, which is also the program."""
        return tuple(self._cells)

    @property
    def ind(self) -> int:
        return self._ind

    @property
    def ptr(self) -> int:
        return self._ptr

    @property
    def halted(self) -> bool:
        """Whether the pointer hit ``@``."""
        return self._done

    # The VM's language-shaped view: Self-modifying circular tape + cursor; ip cursor,
    # memory cells.

    @property
    def ip(self) -> int:
        """The current instruction position."""
        return self._ind

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self._cells)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        instruction: int | WorkspaceVariant = self._ind
        accepted = self._writer.accepted
        if accepted:
            instruction = WorkspaceVariant("pending_output", (instruction, accepted))
        return _WORKSPACE_MODEL.capture(
            cells=tuple(self._cells),
            instruction=instruction,
            pointer=self._ptr,
            input_cursor=self.io.progress(),
            stopped=self._done,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # Copy the tape so later self-modification cannot rewrite history.
        # The halt flag distinguishes the two states on the same ``@`` cell.
        boundary = (
            tuple(self._cells),
            self._ind,
            self._ptr,
            self.io.progress(),
            self._done,
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one cell, advancing the pointers."""
        if self._done:
            return
        cells = self._cells
        char = chr(cells[self._ind])
        byte = None
        if char == "}" and len(cells) == 1:
            # Deleting the last cell would leave nothing to run.
            raise HaltError(
                "'}' deletes the current cell and this is the last one, "
                "so there would be no program left to run",
                hint="retain at least one cell in the program",
            )
        if char == ",":
            with suppress(EOFError):
                byte = self.io.input_char()
        elif char == ".":
            output = chr(cells[self._ptr])
            self._writer.write(
                self.io, output, first=partial(self.io.print_char, output)
            )
        self._ind, self._ptr, self._done, edit = _advance(
            cells, self._ind, self._ptr, byte
        )
        if edit is not None:
            kind, at, value = edit
            if kind == "set":
                cells[at] = value
            elif kind == "insert":
                cells.insert(at, value)
            else:
                del cells[at]


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "circlefuck")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[int, ...], io: IO) -> CompletionReport:
    """Run a Circlefuck program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Circlefuck program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
