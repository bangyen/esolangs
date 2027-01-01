"""Interpreter for Brainfuck.

Syntax:
    ``+`` and ``-`` change the current cell. ``<`` and ``>`` move the pointer.
    ``[ ]`` enclose a loop, ``,`` reads, and ``.`` writes.

Execution:
    The tape extends in both directions. New cells start at zero and values
    wrap modulo 256. A loop runs while the current cell is nonzero.

Input/output:
    ``,`` reads an input character and stores its value modulo 256. ``.``
    writes the character for the current cell. At EOF, ``,`` raises, so
    ``,[.,]`` ends with an error.

Errors:
    ProgramError: Unbalanced brackets.
    InputExhaustedError: ``,`` at EOF.

Decisions:
    * EOF: the page leaves it to the implementation and recommends 0 or
      an unchanged cell ("should normally"); this interpreter raises on an
      exhausted read.
    * ``,`` stores the input character's code point mod 256; ``.`` writes
      ``chr`` of the cell, so 128-255 print as Latin-1.
    * Unbalanced brackets are refused before the run, even where the
      unmatched bracket would never execute.
    * Any other character is a comment and takes no step: the pointer moves
      past it with the command before (docs/limitations.md).
    * ``<`` at the leftmost cell adds a fresh zero cell to its left. The
      wiki permits cells left of the start ("an interpreter may provide
      some"), and its primo and KSab Hello Worlds need four and five.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import cached_property, partial
from typing import Any

from esolangs.languages.brainfuck._native import (
    _advance_compiled,
    _compile,
    _compile_ops,
    _CompiledState,
    _Op,
)
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import HALTED_REPORT, CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.brackets import BracketProgram
from esolangs.runtime.brackets import match_brackets as matches
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, _BufferedOutput

#: The page's eight commands; every other character is a comment.
COMMANDS = "+-<>[],."

type _State = tuple[int, int, tuple[int, ...]]
#: Cursor, pointer, cells to the left, active window, cells to the right.
type _Core = tuple[int, int, Stack[int], int, Stack[int]]

# Keep the proof's grouping even if state storage or cycle snapshots change.
_WORKSPACE_MODEL = WorkspaceModel(
    "brainfuck-v1", ("instruction", "pointer", "tape", "input_cursor")
)


def _advance(
    state: _Core, char: str, brackets: Mapping[int, int], byte: int | None
) -> _Core:
    """Step with the current cell between two stacks, nearest neighbours first."""
    ind, ptr, left, cell, right = state
    if char == "+":
        cell = (cell + 1) % 256
    elif char == "-":
        cell = (cell - 1) % 256
    elif char == ">":
        left = cell, left
        cell, right = right if right is not None else (0, None)
        ptr += 1
    elif char == "<":
        right = cell, right
        if left is None:
            cell = 0
        else:
            cell, left = left
            ptr -= 1
    elif (char == "[" and cell == 0) or (char == "]" and cell != 0):
        ind = brackets[ind]
    elif byte is not None:
        cell = byte % 256
    return ind + 1, ptr, left, cell, right


class _Program(BracketProgram):
    """The source-step view plus a native view compiled only when requested."""

    @cached_property
    def compiled(self) -> tuple[_Op, ...]:
        """Lower source once without rebuilding its validated loop map."""
        return _compile_ops(self.source, self.brackets)


class _Machine:
    """A Brainfuck run: one immutable ``_State``, rebound per step."""

    eof_is_a_value = False

    def __init__(self, code: str | BracketProgram, io: IO) -> None:
        if isinstance(code, BracketProgram):
            self.code, self.brackets = code.source, code.brackets
            #: Comments take no step; ``None`` when the source has none.
            self._skip = code.next_command
        else:
            self.code, self.brackets = code, matches(code)
            self._skip = next_commands(code, COMMANDS)
        self.io = io
        self._writer = _BufferedOutput()
        # ``halted`` is read twice per command; take the length once.
        self.size = len(self.code)
        start = 0 if self._skip is None else self._skip[0]
        self._core: _Core = (start, 0, None, 0, None)

    @property
    def state(self) -> _State:
        return self._core[0], self._core[1], self.tape

    @state.setter
    def state(self, state: _State) -> None:
        ind, ptr, tape = state
        self._core = (
            ind,
            ptr,
            from_values(tape[:ptr]),
            tape[ptr],
            from_values(reversed(tape[ptr + 1 :])),
        )

    @property
    def tape(self) -> tuple[int, ...]:
        _, _, left, cell, right = self._core
        return (*values(left), cell, *reversed(values(right)))

    @property
    def ptr(self) -> int:
        return self._core[1]

    @property
    def ind(self) -> int:
        return self._core[0]

    def input_position(self) -> int:
        """Report the input cursor for the growth detector."""
        return self.io.progress()

    @property
    def halted(self) -> bool:
        return self._core[0] >= self.size

    # VM view.

    @property
    def ip(self) -> int:
        """The current instruction position."""
        return self.ind

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.tape)

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # Tape plus input cursor (a repeat that ignores consumed input is
        # not a cycle).
        boundary = (*self.state, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one command, advancing the code position.

        The shell handles input and output before committing the new state.
        """
        state = self._core
        if state[0] >= self.size:
            return
        ind, _, _, cell, _ = state
        value = None
        char = self.code[ind]
        if char == ".":
            byte = chr(cell)
            self._writer.write(self.io, byte, first=partial(self.io.print_char, byte))
        elif char == ",":
            # ``input_char`` is a whole code point.  Unreduced, ``,.`` echoed
            # an emoji while ``,+.`` printed ``\x01``.
            try:
                value = self.io.input_char()
            except EOFError:
                if not self.eof_is_a_value:
                    raise
                value = 0
        core = _advance(state, char, self.brackets, value)
        if (skip := self._skip) is not None:
            core = (skip[core[0]], *core[1:])
        self._core = core

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Project control, the whole allocated tape and consumed input for proofs."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=(
                WorkspaceVariant("pending_output", (self.ind, accepted))
                if accepted
                else self.ind
            ),
            pointer=self.ptr,
            tape=self.tape,
            input_cursor=self.io.progress(),
        )


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the loop map and lazily share native compilation across runs."""
    source = require_text_source(source, options, "Brainfuck")
    program = _Program.parse(source, commands=COMMANDS)

    def build(io: IO) -> _Machine:
        return _Machine(program, io)

    def execute(io: IO) -> CompletionReport:
        return _execute(program.compiled, io)

    return RuntimePlan(build, execute)


def _execute(code: str | tuple[_Op, ...], io: IO) -> CompletionReport:
    """Run source or retained native operations with a fresh mutable tape."""
    ops = _compile(code) if isinstance(code, str) else code
    tape = bytearray(1)
    state: _CompiledState = (0, 0)
    while state[0] < len(ops):
        state = _advance_compiled(state, ops, tape, io)
    return HALTED_REPORT


def run(code: str, io: IO) -> None:
    """Run compact operations on a fresh tape."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
