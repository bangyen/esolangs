"""6-5: a tape language spelled in digits.

A pointer walks a tape of integer cells that starts as one zero.  The
program is read left to right, one instruction at a time.  ``0`` halts, as
does running off the end.

Syntax:
    ``5``, ``6``: add 5, 6 to the cell.  ``2``, ``9``: subtract 5, 6.
    ``1``: move the pointer two cells right.  ``3``: one cell left.
    ``A``: print the cell as a character.  ``B``: read one into it.
    ``4``: a marker.  ``8n``: jump to the n-th marker.
    ``7n``: skip the next instruction when the cell equals n.
    ``C``: a comment to the end of the line.  Any other character is ignored.
    The operand n is the next character, read as a digit: ``0``-``9``, then
    ``A``=10 onward.

Errors:
    HaltError: ``A`` prints a cell outside the character range.
    InputExhaustedError: ``B`` at EOF.

Decisions:
    * The wiki names no failures: an ``8n`` with no n-th marker falls
      through, and an ignored character is no instruction for ``7n`` to skip.
      ``A`` out of range and ``B`` at EOF raise, as above.
    * Characters the page does not list are ignored; it shows only spaces
      and newlines between instructions.
    * An operand is the next raw character: a digit, a letter of either case
      (``A``/``a`` = 10), any other character its code minus 55; a ``7`` or
      ``8`` last in the program reads 0.
    * Cells are unbounded integers and ``A``/``B`` use code points, where
      the page says ASCII and "1 byte".
    * ``3`` at the leftmost cell grows the tape a zero cell on the left: the
      spec says nothing about the left edge, and cells left of the start are
      allowed.
    * The page's Hello, World! prints ``Hello, World``: its program and
      comments stop at ``d``, and no line makes 33.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from functools import partial
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.six_five.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._focused_tape import Tape, cells, focus, move_left, move_right
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import line_end
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput

#: The largest value ``A`` can print.  Outputting a cell outside the valid
#: character range is an invalid operation, not a wrap or a truncation.
_MAX_CHAR = 0x10FFFF

#: ``(ind, cell, tape)``: the token cursor, the cell pointer, and the tape,
#: a tuple so a state is a hashable value.  The tokens stay out: they never
#: change, and are a parameter to the transition instead.
type _State = tuple[int, int, tuple[int, ...]]
type _Core = tuple[int, int, Tape]

#: What each arithmetic instruction adds to the cell.
_ADD = {"5": 5, "6": 6, "2": -5, "9": -6}


def _operand(tok: str) -> int:
    """Return a ``7n``/``8n`` operand: a digit, then ``A``=10 onward.

    Any character decodes (a newline is -45); a ``7`` or ``8`` last in the
    program has none and reads 0.
    """
    if len(tok) < 2:
        return 0
    char = tok[1]
    if char.isdecimal():
        return int(char)
    upper = char.upper()
    return ord(upper if len(upper) == 1 else char) - 55


def _tokens(code: str) -> list[str]:
    """Split a program into instructions, merging each 7/8 with its operand.

    A ``C`` not operand to ``7``/``8`` starts a comment to end of line.
    Whitespace and other non-instructions are dropped, so ``7n`` "skips the
    next instruction", not a blank (``70 6`` skips the ``6``).
    """
    toks: list[str] = []
    i = 0
    while i < len(code):
        if code[i] == "C":
            # In ``78C`` the 8 is an operand, so C starts a comment.
            end = line_end(code, i)
            if end < 0:
                break
            i = end
        elif code[i] in "78" and i + 1 < len(code):
            toks.append(code[i : i + 2])
            i += 2
        elif code[i] not in "0123456789AB":
            i += 1
        else:
            toks.append(code[i])
            i += 1
    return toks


def _markers(toks: Sequence[str]) -> tuple[int, ...]:
    """Return the index of every ``4`` marker, in program order."""
    return tuple(j for j, tok in enumerate(toks) if tok == "4")


def _marker(markers: tuple[int, ...], nth: int) -> int | None:
    """Return the index of the ``nth`` ``4`` marker, or None if absent."""
    if 1 <= nth <= len(markers):
        return markers[nth - 1]
    return None


def _advance(
    state: _State,
    toks: Sequence[str],
    byte: int | None = None,
    markers: tuple[int, ...] | None = None,
) -> _State:
    ind, cell, tape = state
    ind, cell, focused = _advance_core(
        (ind, cell, focus(tape, cell)), toks, byte, markers
    )
    return ind, cell, cells(focused)


def _advance_core(
    state: _Core,
    toks: Sequence[str],
    byte: int | None = None,
    markers: tuple[int, ...] | None = None,
) -> _Core:
    """Return the state after executing one token.

    ``1`` moves right two and grows the tape; ``3`` moves back one, and at
    cell 0 grows the tape one zero cell on the left instead.  A missing
    ``8n`` marker leaves the cursor; ``0`` halts by putting it past the end.
    ``markers`` is :func:`_markers` of ``toks``.
    """
    ind, cell, tape = state
    tok = toks[ind]
    if tok == "1":
        cell += 2
        tape = move_right(move_right(tape))
    elif tok == "3":
        cell = max(0, cell - 1)
        tape = move_left(tape)
    elif tok in _ADD:
        tape = tape[0], tape[1] + _ADD[tok], tape[2]
    elif tok[0] == "8":
        if markers is None:
            markers = _markers(toks)
        target = _marker(markers, _operand(tok))
        if target is not None:
            ind = target
    elif tok[0] == "7":
        if tape[1] == _operand(tok):
            ind += 1  # skip the next instruction
    elif tok == "0":
        return (len(toks), cell, tape)  # halt
    elif tok == "B":
        tape = tape[0], byte if byte is not None else 0, tape[2]
    return (ind + 1, cell, tape)


_WORKSPACE_MODEL = WorkspaceModel(
    "six-five-v1", ("accumulator", "tape", "instruction", "input_cursor")
)


type _Image = tuple[tuple[str, ...], tuple[int, ...]]


def _prepare_source(code: str) -> _Image:
    tokens = tuple(_tokens(code))
    return tokens, _markers(tokens)


class _Machine:
    """Per-run 6-5 state: the tokens, cell, tape, and cursor."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Tokenize ``code`` and reset the cell, tape, and cursor."""
        self.io = io
        self._writer = _BufferedOutput()
        self.toks, self.markers = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        # ``halted`` is read twice per token -- once by ``run``'s loop and
        # once by ``step``'s guard -- so the length is taken once here.
        self.size = len(self.toks)
        self._core: _Core = (0, 0, (None, 0, None))

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return self.ind, self.cell, self.tape

    @state.setter
    def state(self, state: _State) -> None:
        ind, cell, tape = state
        self._core = ind, cell, focus(tape, cell)

    @property
    def ind(self) -> int:
        return self._core[0]

    @property
    def cell(self) -> int:
        return self._core[1]

    @property
    def tape(self) -> tuple[int, ...]:
        return cells(self._core[2])

    # The growth detector's view.  The pointer is ``cell`` here, so it is
    # aliased to the name ``_TapeMachine`` asks for.  6-5
    # qualifies for that protocol: ``3`` at cell 0 prepends a zero and
    # leaves the pointer at index 0, so ``ptr`` counts from the leftmost
    # cell and a period that grows left passes ``ptr == 0``, which the
    # certificate's ``m >= 1`` condition rejects; and every
    # other command reads or writes only ``tape[cell]``.  ``1`` moves *two*
    # cells and appends two zeros rather than one; that is still fresh
    # rightward growth, and the certificate checks the tape grew by exactly
    # the displacement rather than by one.

    @property
    def ptr(self) -> int:
        """The cell pointer, under the name the growth detector reads."""
        return self._core[1]

    def input_position(self) -> int:
        """Report the input cursor for the growth detector."""
        return self.io.progress()

    @property
    def halted(self) -> bool:
        """Whether the cursor has passed the last token."""
        return self._core[0] >= self.size

    # The VM's language-shaped view: Token tape + cursor; ip the cursor, memory the
    # cell tape.

    @property
    def ip(self) -> int:
        """The current instruction position."""
        return self._core[0]

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of cycle grouping."""
        instruction: int | WorkspaceVariant = self.ind
        accepted = self._writer.accepted
        if accepted:
            instruction = WorkspaceVariant("pending_output", (instruction, accepted))
        return _WORKSPACE_MODEL.capture(
            accumulator=self.cell,
            tape=self.tape,
            instruction=instruction,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # Not the state's order: reordering would change every stored hash.
        ind, cell, tape = self.state
        boundary = (cell, tape, ind, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one token, advancing the cursor.

        ``A``'s range check is here with the print: an out-of-range cell is an
        invalid operation, not a value to truncate.
        """
        if self.halted:
            return
        ind, cell, tape = self._core
        tok = self.toks[ind]
        byte = None
        if tok == "A":
            if not 0 <= tape[1] <= _MAX_CHAR:
                raise HaltError(
                    f"'A' prints cell {cell} as a character and it holds "
                    f"{tape[1]}, outside 0..{_MAX_CHAR}",
                    hint="keep the output cell between 0 and 1114111",
                )
            output = chr(tape[1])
            self._writer.write(
                self.io, output, first=partial(self.io.print_char, output)
            )
        elif tok == "B":
            byte = self.io.input_char()
        self._core = _advance_core(self._core, self.toks, byte, self.markers)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain parsed source and give each invocation fresh state."""
    source = require_text_source(source, options, "six_five")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a 6-5 program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a 6-5 program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
