"""Interpreter for Deadfish.

Syntax:
    ``i`` increments the accumulator, ``d`` decrements it, ``s`` squares it,
    and ``o`` prints it. The optional ``h`` halts. Noncommands are ignored
    and take no step (docs/limitations.md).

Execution:
    Jonathan Todd Skinner's language uses one accumulator, starting
    at 0. After each command, it resets to 0 at exactly -1 or 256.
    ``iissso`` prints 0 by reaching 256. ``diissisdo`` reaches 289 without
    resetting, then decrements and prints 288.

Input/output:
    There is no input. Each ``o`` writes a decimal number followed by a
    newline. The registry has no Boolean generator for Deadfish, and
    ``esolangs list --details`` marks it ``int``.

Decisions:
    * The interpreter follows the exact reset values in the wiki's examples.
      The original C comment describes a range check.
    * The wiki specifies that errors are not acknowledged. Unrecognized
      characters therefore do not raise ``ProgramError`` or ``HaltError``.
      The page's shell also prints a newline for one; a program file has no
      prompt, so they print nothing here.
    * A newline after each number matches the wiki transcript and separates
      consecutive outputs such as 1 and 2.
    * The wiki says ``iissis o`` prints 17; its commands reach 289, the value
      listed for the next program.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.languages.deadfish.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.comments import past_comments
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer

#: Reset from exactly these two; a range check is the C comment's bug.
_TRAPS = (-1, 256)


#: The page's commands; every other character is a comment.
_COMMANDS = "idsoh"

#: ``(ind, value, stopped)``: position, accumulator, whether ``h`` ran.
type _State = tuple[int, int, bool]

_WORKSPACE_MODEL = WorkspaceModel(
    "deadfish-v1", ("source", "instruction", "accumulator", "stopped", "input_cursor")
)


def _advance(state: _State, code: str) -> tuple[_State, str | None]:
    """Return the state after one character, and the text it prints.

    The reset follows every command, so it sits after the dispatch rather
    than inside each arithmetic branch.
    """
    ind, value, _stopped = state
    command = code[ind]
    if command == "h":
        return (ind, value, True), None
    if command == "i":
        value += 1
    elif command == "d":
        value -= 1
    elif command == "s":
        value *= value
    if value in _TRAPS:
        value = 0
    output = f"{format_integer(value)}\n" if command == "o" else None
    return (past_comments(code, ind + 1, _COMMANDS), value, False), output


class _Machine:
    """The source, the read position and the one accumulator."""

    def __init__(self, code: str, io: IO) -> None:
        self.code = code
        self.io = io
        self.state: _State = (past_comments(code, 0, _COMMANDS), 0, False)
        self._writer = _BufferedOutput()

    @property
    def halted(self) -> bool:
        ind, _value, stopped = self.state
        return stopped or ind >= len(self.code)

    @property
    def ind(self) -> int:
        return self.state[0]

    @property
    def value(self) -> int:
        return self.state[1]

    @property
    def ip(self) -> int:
        return self.state[0]

    @property
    def memory(self) -> list[int]:
        return [self.state[1]]

    def snapshot(self) -> tuple[object, ...]:
        boundary = (self.code, *self.state, self.io.progress())
        return self._writer.snapshot(boundary)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture named semantic fields independently of cycle grouping."""
        instruction, accumulator, stopped = self.state
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            source=self.code,
            instruction=(
                instruction
                if accepted is None
                else WorkspaceVariant("pending_output", (instruction, accepted))
            ),
            accumulator=accumulator,
            stopped=stopped,
            input_cursor=self.io.progress(),
        )

    def step(self) -> None:
        if self.halted:
            return
        state, out = _advance(self.state, self.code)
        if out is not None:
            io = self.io
            if isinstance(io, ScriptedIO):
                self._writer.write(io, out)
            else:
                self.state = state
                io.print_str(out)
                return
        self.state = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind fresh machines; deadfish has no runtime options."""
    source = require_text_source(source, options, "deadfish")
    return RuntimePlan(partial(_Machine, source), partial(_execute, source))


def _execute(code: str, io: IO) -> CompletionReport:
    """Run a Deadfish program, printing a line per ``o``."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Deadfish program, printing a line per ``o``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
