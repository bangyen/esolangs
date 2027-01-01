"""Interpreter for Suffolk.

Syntax and execution:
    ``>`` moves right, ``<`` adds the cell to the accumulator and rewinds,
    ``!`` sets the cell to cell + 1 - accumulator (at least zero), zeroes the
    accumulator and rewinds, ``,`` reads a character, ``.`` prints the
    accumulator minus one; the code reruns forever.  ``self_halts`` is
    ``False``: it does not promise the run never ends -- a read that runs out of
    input ends it.  :func:`run` otherwise stops silently the first time a
    state repeats, checked before every command (not per pass): cursor, pointer,
    accumulator, tape, input cursor, EOF flag.  There is no pass count.

Input/output:
    Each ``,`` reads the next character and adds its code to the
    accumulator; ``.`` prints the accumulator minus one.  At EOF ``,`` zeroes
    the accumulator and ends the scripted run, never raising.

Errors:
    ProgramError: Empty program; ``.`` above U+10FFFF.

Decisions:
    * The run stops at the first repeated state, the repo's convention for a
      periodic run; the page's code "is rerun from the start, in a
      continuous infinite loop", so a program whose passes repeat (66 ``!``
      then ``<.``) prints ``A`` once, not forever.
    * The wiki has EOF zero the accumulator and the code rerun; this also
      ends the scripted run there.
    * Any other character is a comment and takes no step: the cursor passes
      it with the command before, wrapping to the start.  A program with no
      command at all passes its comments one a step, as there is no command
      to move to; it repeats after one pass and stops.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.languages.suffolk.lifecycle import CAPABILITIES
from esolangs.runtime import persistent
from esolangs.runtime._drive import drive_until_repeat
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

#: The page's commands; every other character is a comment.
COMMANDS = "><!,."

#: ``(ind, ptr, acc, tape)``: an immutable value, rebound per step.  No
#: halted flag: Suffolk has no instruction-level halt.
type _State = tuple[int, int, int, tuple[int, ...]]


type _Core = tuple[int, int, int, persistent.Chunked[int]]


def _cyclic_skip(code: str) -> tuple[int, ...] | None:
    """Map each position to the first command at or after it, wrapping.

    ``None`` when every character is a command, or none is (nothing to skip
    to).
    """
    table = next_commands(code, COMMANDS)
    if table is None or table[0] == len(code):
        return None
    return tuple(i if i < len(code) else table[0] for i in table[:-1])


def _advance(
    state: _Core,
    code: str,
    byte: int | None = None,
    skip: tuple[int, ...] | None = None,
) -> _Core:
    """Return the state after executing one command.

    ``,``'s read and ``.``'s print are the caller's: the read arrives as
    ``byte`` already summed or zeroed.  ``<`` sums and rewinds; ``!`` writes
    the clamped value and clears pointer and accumulator; the cursor wraps.
    ``skip`` is :func:`_cyclic_skip` of the code: a comment takes no step.
    """
    ind, ptr, acc, tape = state
    sym = code[ind]
    if sym == ">":
        ptr += 1
        if ptr >= len(tape[0][0]) and ptr == persistent.length(tape):
            tape = persistent.append(tape, 0)
    elif sym == "<":
        cells = tape[0][0]
        acc += cells[ptr] if ptr < len(cells) else persistent.get(tape, ptr)
        ptr = 0
    elif sym == "!":
        if len(tape) == len(tape[0]) == 1:
            cells = tape[0][0]
            cells = (*cells[:ptr], max(0, cells[ptr] + 1 - acc), *cells[ptr + 1 :])
            tape = ((cells,),)
        else:
            tape = persistent.put(
                tape, ptr, max(0, persistent.get(tape, ptr) + 1 - acc)
            )
        ptr = acc = 0
    elif sym == ",":
        acc = byte if byte is not None else 0
    ind += 1
    ind = 0 if ind == len(code) else ind
    return (ind if skip is None else skip[ind], ptr, acc, tape)


_WORKSPACE_MODEL = WorkspaceModel(
    "suffolk-v1",
    ("instruction", "pointer", "accumulator", "tape", "input_cursor", "exhausted"),
)


class _Machine:
    """Per-run Suffolk state: the code, tape, and accumulator."""

    #: Non-reading execution needs a repeat certificate; EOF ends scripted input.
    self_halts = False
    completion = CAPABILITIES.completion

    def __init__(self, code: str, io: IO) -> None:
        """Store ``code`` and start the tape and accumulator at zero.

        ``code`` must be non-empty.
        """
        if not code:
            raise syntax_error(
                "Suffolk program cannot be empty",
                (
                    "provide a nonempty program; , reads input and ends the "
                    "scripted run at EOF"
                ),
            )
        self.io = io
        self._writer = _BufferedOutput()
        self.code = code
        self._skip = _cyclic_skip(code)
        start = 0 if self._skip is None else self._skip[0]
        self._core: _Core = (start, 0, 0, (((0,),),))
        self._exhausted = False

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return self.ind, self.ptr, self.acc, self.tape

    @state.setter
    def state(self, state: _State) -> None:
        ind, ptr, acc, tape = state
        self._core = ind, ptr, acc, persistent.chunked(tape)

    @property
    def ind(self) -> int:
        return self._core[0]

    @property
    def ptr(self) -> int:
        return self._core[1]

    @property
    def acc(self) -> int:
        return self._core[2]

    @property
    def tape(self) -> tuple[int, ...]:
        tape = self._core[3]
        return (
            tape[0][0] if len(tape) == len(tape[0]) == 1 else persistent.flatten(tape)
        )

    @property
    def halted(self) -> bool:
        """Whether EOF zeroed the accumulator and ended this scripted run."""
        return self._exhausted

    # ``_AffineMachine`` (growing-cell hang certificate): control never
    # reads a value, and every write is affine but ``!``'s ``max(0, ...)``,
    # which ``clamp_slack`` exposes.

    @property
    def key(self) -> tuple[int, int, int]:
        """The equality-compared state: cursor, pointer, and tape width."""
        ind, ptr, _acc, tape = self._core
        return (ind, ptr, persistent.length(tape))

    @property
    def values(self) -> tuple[int, ...]:
        """The unbounded values: the accumulator, then the cells."""
        _ind, _ptr, acc, tape = self.state
        return (acc, *tape)

    @property
    def clamp_slack(self) -> int | None:
        """``!``'s clamped quantity before it is clamped, else ``None``.

        ``max(0, tape[ptr] + 1 - acc)``: the one place a value steers the machine.
        """
        ind, ptr, acc, tape = self._core
        if self.code[ind] != "!":
            return None
        return persistent.get(tape, ptr) + 1 - acc

    def input_position(self) -> int:
        """Return the input cursor, so a reading loop is not a repeat."""
        return self.io.progress()

    # The VM's language-shaped view: Tape + accumulator; ip the cursor, memory the tape.

    @property
    def ip(self) -> int:
        """The current instruction position."""
        return self._core[0]

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        instruction, pointer, accumulator, tape = self.state
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=WorkspaceVariant("pending_output", (instruction, accepted))
            if accepted
            else instruction,
            pointer=pointer,
            accumulator=accumulator,
            tape=tape,
            input_cursor=self.io.progress(),
            exhausted=self._exhausted,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection.

        No pass count (it never steers, and would reduce the detector to a step
        budget).  The input cursor is required: without it two generated
        programs that read once more and hit EOF were called periodic.
        """
        return self._boundary(self.state)

    def repeat_key(self) -> tuple[object, ...]:
        """Keep unchanged tape chunks shared between repeat checkpoints."""
        return self._boundary(self._core)

    def _boundary(self, state: _Core | _State) -> tuple[object, ...]:
        boundary = (*state, self.io.progress(), self._exhausted)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one command, wrapping to the start at the end of the code.

        ``,`` hands the transition the new accumulator: the sum on a character,
        zero at EOF.
        """
        if self._exhausted:
            return
        ind, _ptr, acc, _tape = self._core
        sym = self.code[ind]
        byte = None
        if sym == ",":
            try:
                byte = acc + self.io.input_char()
            except EOFError:
                byte = 0
                self._exhausted = True
        elif sym == "." and acc:
            char = chr(acc - 1)
            self._writer.write(self.io, char, first=partial(self.io.print_char, char))
        self._core = _advance(self._core, self.code, byte, self._skip)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind fresh machines; suffolk has no runtime options."""
    source = require_text_source(source, options, "suffolk")
    return RuntimePlan(partial(_Machine, source), partial(_execute, source))


def _execute(code: str, io: IO) -> CompletionReport:
    """Run until EOF zeroes the accumulator or a state repeats."""
    machine = _Machine(code, io)
    return drive_until_repeat(machine, key=machine.repeat_key)


def run(code: str, io: IO) -> None:
    """Run until EOF zeroes the accumulator or a state repeats."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
