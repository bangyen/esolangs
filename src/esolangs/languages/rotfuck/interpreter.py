"""Interpreter for ROTfuck.

Syntax and execution:
    Brainfuck whose program rotates: every executed command turns all
    non-comment characters one step around ``+-><,.[]``.  A comment is passed
    over without rotating and takes no step: the cursor moves past it with
    the command before, and only executed commands advance the rotation.
    Tape as plain Brainfuck: 8-bit.  The rotation count is tracked and the
    effective character derived, not the text rewritten.  Brackets seek their
    partner in the program as it stands, then the program rotates; a jump, ``[``
    or ``]``, resumes at the instruction after the partner (partner + 1).
    Unbalanced sources are legal.

Errors:
    InputExhaustedError: ``,`` at EOF.
    HaltError: A partnerless bracket that fires: the run aborts with this
        error (not a clean halt), before that bracket rotates.

Decisions:
    * The cycle turns backward, ``+`` into ``]``: the page's cat ``,[`` echoes
      only so, its ``,`` turning the ``[`` into ``.``, where forward turns it
      into a ``]`` that fires unmatched.  "Rotated right" agrees: the list
      shifted one place right puts ``]`` where ``+`` stood.  The prose's
      ``+`` -> ``-`` then says where ``+`` moves in the list, not what the
      ``+`` in the source becomes.
    * The rotation comes "after the instruction is executed", and the jump
      is part of executing it, so a bracket seeks before the rotation.
    * ``<`` at the leftmost cell grows the tape a zero cell on the left (the
      spec says nothing about the left edge, so a cell left of the start is
      allowed).
    * A jump resumes at partner + 1, not on the partner, which would rotate
      once more: ``+[-.`` prints 1 then 0, not 1 then 1.  The page says only
      "jump back to the matching ``[``", so generated programs fire no ``]``
      and answer under either landing.
    * The tape is plain Brainfuck's, 8-bit, so ``,`` stores a code point
      mod 256 though the page prints "the Unicode character"; ``,`` at EOF
      raises; an unbalanced source runs until a partnerless bracket fires.
      The page fixes none of these.
"""

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.rotfuck.cycle import CYCLE
from esolangs.languages.rotfuck.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, _BufferedOutput

_COMMANDS = frozenset(CYCLE)


#: One instant of a run: ``(tape, ptr, ind, rot)`` -- the cells, the cell
#: pointer, the cursor, and how many commands have executed.  A value
#: :func:`_advance` maps forward, with the tape as a ``tuple``.
#:
#: ``rot`` is the language.  The source text never changes, but the
#: *effective* command at a position is its character advanced ``rot``
#: steps along the cycle, so the rotation count is what a step is really
#: reading -- which is why it belongs in the state and the characters do
#: not.
type _State = tuple[tuple[int, ...], int, int, int]

_WORKSPACE_MODEL = WorkspaceModel(
    "rotfuck-v1", ("rotation", "tape", "pointer", "instruction", "input_cursor")
)


def _at(chars: tuple[str, ...], rot: int, i: int, cycle: str) -> str:
    """Return the effective command at ``i`` under rotation ``rot``.

    The index is a cycle scan: the 46% scan share the old comment cited
    came from a different workload, and the table earned nothing
    measurable on this repo's fresh-machine-per-row workload.
    """
    char = chars[i]
    if char not in cycle:
        # A comment: passed over without rotating.
        return char
    return cycle[(cycle.index(char) + rot) % 8]


def _partner(
    chars: tuple[str, ...], rot: int, i: int, cycle: str, step: int
) -> int | None:
    """Return the bracket matching the effective one at ``i``, if any.

    ``step`` is 1 to scan right from a ``[`` and -1 to scan left from a ``]``.
    """
    opener, closer = ("[", "]") if step == 1 else ("]", "[")
    depth = 1
    j = i + step
    while 0 <= j < len(chars):
        ch = _at(chars, rot, j, cycle)
        if ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return j
        j += step
    return None


def _jump(chars: tuple[str, ...], rot: int, ind: int, cycle: str) -> int:
    """Return the cursor after the firing bracket at ``ind``: one past its partner."""
    char = _at(chars, rot, ind, cycle)
    partner = _partner(chars, rot, ind, cycle, 1 if char == "[" else -1)
    if partner is None:
        raise HaltError(
            f"an executed '{char}' has no bracket partner",
            hint="pair each executed [ with a matching ]",
        )
    return partner + 1


#: Characters, the cycle, and the comment-skipping table (comments take no
#: step; ``None`` when the source has none).
type _Image = tuple[tuple[str, ...], str, tuple[int, ...] | None]


def _prepare_source(code: str) -> _Image:
    return tuple(code), CYCLE, next_commands(code, _COMMANDS)


class _Program:
    """A ROTfuck program with an implicit rotation count."""

    def __init__(self, chars: tuple[str, ...], cycle: str) -> None:
        """Bind immutable source to a zero rotation count."""
        self._chars = chars
        self._rot = 0
        self.cycle = cycle
        self._jumps: dict[tuple[int, int], int] = {}

    def rotation(self) -> int:
        """Return how many commands have executed (the implicit rotation)."""
        return self._rot

    def set_rotation(self, rot: int) -> None:
        """Set the rotation count, for a caller that computed it elsewhere."""
        self._rot = rot

    def at(self, i: int) -> str:
        """Return the effective command at ``i`` under the current rotation."""
        return _at(self._chars, self._rot, i, self.cycle)

    def jump(self, ind: int) -> int:
        """Resolve a firing bracket once per offset and effective rotation."""
        key = (ind, self._rot % 8)
        if key not in self._jumps:
            self._jumps[key] = _jump(self._chars, self._rot, ind, self.cycle)
        return self._jumps[key]


type _Tape = tuple[Stack[int], int, Stack[int]]


def _cells(tape: _Tape) -> tuple[int, ...]:
    left, cell, right = tape
    return (*values(left), cell, *reversed(values(right)))


def _advance_decoded(
    tape: _Tape,
    ptr: int,
    ind: int,
    rot: int,
    char: str,
    byte: int | None,
    jump: int | None,
) -> tuple[_Tape, int, int, int]:
    """Apply a decoded command to the current cell and its shared stack tails."""
    left, cell, right = tape
    if char == ">":
        left = cell, left
        cell, right = right or (0, None)
        ptr += 1
    elif char == "<":
        right = cell, right
        if left is None:
            cell = 0
        else:
            cell, left = left
            ptr -= 1
    elif char == "+":
        cell = (cell + 1) % 256
    elif char == "-":
        cell = (cell - 1) % 256
    elif char == ",":
        cell = (byte or 0) % 256
    return (
        (left, cell, right),
        ptr,
        ind + 1 if jump is None else jump,
        rot + (char in _COMMANDS),
    )


def _transition(
    prog: _Program, tape: _Tape, ptr: int, ind: int, char: str, byte: int | None
) -> tuple[_Tape, int, int, int]:
    jump = None
    if char in "[]" and (char == "[") == (tape[1] == 0):
        jump = prog.jump(ind)
    return _advance_decoded(tape, ptr, ind, prog.rotation(), char, byte, jump)


def _advance(
    state: _State,
    chars: tuple[str, ...],
    byte: int | None = None,
    cycle: str = CYCLE,
) -> _State:
    """Return the state after executing the command under the cursor.

    A firing bracket seeks *before* the rotation and lands one past the
    partner.  A comment advances without rotating; a false-guarded bracket
    does rotate.
    """
    cells, ptr, ind, rot = state
    tape = from_values(cells[:ptr]), cells[ptr], from_values(reversed(cells[ptr + 1 :]))
    prog = _Program(chars, cycle)
    prog.set_rotation(rot)
    tape, ptr, ind, rot = _transition(prog, tape, ptr, ind, prog.at(ind), byte)
    skip = next_commands(chars, frozenset(cycle))
    return _cells(tape), ptr, ind if skip is None else skip[ind], rot


class _Machine:
    """Per-run ROTfuck state: the rotating program, tape, pointer, and cursor.

    Rotation mod 8, tape and cursor determine the next command, so a revisit
    is a cycle.
    """

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Start with an empty tape at the origin and a fresh program."""
        self.io = io
        self._writer = _BufferedOutput()
        chars, cycle, self._skip = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.prog = _Program(chars, cycle)
        self._tape: _Tape = (None, 0, None)
        self.ptr = 0
        self.ind = 0 if self._skip is None else self._skip[0]
        self._size = len(chars)

    @property
    def halted(self) -> bool:
        """Whether the cursor has reached the end of the source."""
        return self.ind >= self._size

    # The VM's language-shaped view: Rotating tape + cursor; ip the cursor, memory the
    # tape.

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.tape)

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection.

        The rotation goes in mod 8: every effective command is its character
        turned ``rot % 8`` places (:func:`_at`), and the jump cache keys on
        the same, so two states eight rotations apart behave alike.  The
        unbounded count made every snapshot new, and no loop was provable.
        """
        boundary = (
            self.prog.rotation() % 8,
            self.tape,
            self.ptr,
            self.ind,
            self.io.progress(),
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    @property
    def tape(self) -> tuple[int, ...]:
        """Return an immutable tape view in address order."""
        return _cells(self._tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of cycle grouping."""
        instruction: int | WorkspaceVariant = self.ind
        accepted = self._writer.accepted
        if accepted:
            instruction = WorkspaceVariant("pending_output", (instruction, accepted))
        return _WORKSPACE_MODEL.capture(
            rotation=self.prog.rotation(),
            tape=self.tape,
            pointer=self.ptr,
            instruction=instruction,
            input_cursor=self.io.progress(),
        )

    def step(self) -> None:
        """Execute one command, advancing the cursor and rotation.

        Both ports consult the effective character, not the source one.
        """
        if self.halted:
            return
        char = self.prog.at(self.ind)

        byte = None
        if char == ".":
            output = chr(self._tape[1])
            self._writer.write(
                self.io, output, first=partial(self.io.print_char, output)
            )
        elif char == ",":
            byte = self.io.input_char()

        self._tape, self.ptr, ind, rot = _transition(
            self.prog, self._tape, self.ptr, self.ind, char, byte
        )
        self.ind = ind if self._skip is None else self._skip[ind]
        self.prog.set_rotation(rot)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the source characters and the rotation cycle."""
    image = _prepare_source(require_text_source(source, options, "ROTfuck"))
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a ROTfuck program to completion."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a ROTfuck program to completion."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
