r"""Interpreter for Underload.

Syntax and execution:
    Parentheses push their contents, ``~:!*a`` transform stack strings, ``^``
    splices the top string immediately after itself, and ``S`` outputs one.
    An empty program is valid.

Errors:
    HaltError: an unknown command, whitespace outside parentheses included;
        unbalanced parentheses; stack underflow.

Decisions:
    * The spec's ``"`` quoting of ``[]<>"`` is not implemented: the wiki
      notes that no known interpreter, the reference included, implements it.
    * Whitespace outside parentheses is an unknown command: the page says
      "Pretty much anything whose behaviour isn't specifically given here
      ... is an error", and its multi-line examples break lines inside a
      dropped string, ``(`` newline ``)!``, never bare.
    * Unbalanced parentheses halt when reached, after any earlier output,
      rather than before the run.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.underload.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput

type _State = tuple[str, int, tuple[str, ...]]
type _Stack = tuple[str, _Stack] | None
type _Core = tuple[str, int, _Stack]
type _Effect = str | None


def _element(program: str, start: int) -> tuple[str, int]:
    """Return a parenthesized element's contents and following offset."""
    depth = 1
    at = start + 1
    while at < len(program) and depth:
        if program[at] == "(":
            depth += 1
        elif program[at] == ")":
            depth -= 1
        at += 1
    if depth:
        raise HaltError("unmatched Underload '('", hint="close the string with ')'")
    return program[start + 1 : at - 1], at


def _advance(state: _Core) -> tuple[_Core, _Effect]:
    """Execute one command; return the next state and any string printed."""
    program, at, stack = state
    if at >= len(program):
        return state, None
    command = program[at]
    if command == "(":
        value, after = _element(program, at)
        return (program, after, (value, stack)), None
    if command == ")":
        raise HaltError("unmatched Underload ')'", hint="open the string with '('")
    if command not in "~:!*a^S":
        raise HaltError(
            f"unknown Underload command {command!r}",
            hint="use () strings and ~ : ! * a ^ S commands",
        )
    if stack is None or (command in "~*" and stack[1] is None):
        raise HaltError(
            "Underload stack underflow",
            hint="leave enough stack entries for the operation to consume",
        )
    top, rest = stack
    printed = None
    match command:
        case "~":  # swap
            assert rest is not None
            stack = (rest[0], (top, rest[1]))
        case ":":  # duplicate
            stack = (top, stack)
        case "!":  # drop
            stack = rest
        case "*":  # concatenate, the lower string first
            assert rest is not None
            stack = (rest[0] + top, rest[1])
        case "a":  # enclose in parentheses
            stack = (f"({top})", rest)
        case "^":  # run the string next; the text already run is dropped
            # Kept, it was 71.6M of a 32.5k program's chars after 3,859 splices.
            return (top + program[at + 1 :], 0, rest), None
        case _:  # "S": print
            stack, printed = rest, top
    return (program, at + 1, stack), printed


_WORKSPACE_MODEL = WorkspaceModel(
    "underload-v1", ("program", "instruction", "stack", "input_cursor")
)


class _Machine:
    """Underload's growing program and string stack."""

    def __init__(self, code: str, io: IO) -> None:
        self.code = code
        self.io = io
        self._writer = _BufferedOutput()
        self._core: _Core = (code, 0, None)

    @property
    def state(self) -> _State:
        program, at, cell = self._core
        values = []
        while cell is not None:
            value, cell = cell
            values.append(value)
        return program, at, tuple(reversed(values))

    @state.setter
    def state(self, state: _State) -> None:
        program, at, values = state
        stack: _Stack = None
        for value in values:
            stack = value, stack
        self._core = program, at, stack

    @property
    def halted(self) -> bool:
        return self._core[1] >= len(self._core[0])

    @property
    def ip(self) -> int:
        return self._core[1]

    @property
    def stack(self) -> list[object]:
        return list(self.state[2])

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            program=self._core[0],
            instruction=(
                WorkspaceVariant("pending_output", (self._core[1], accepted))
                if accepted
                else self._core[1]
            ),
            stack=self.state[2],
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        # Only the unrun text: with the text already run, ``(:^):^`` never repeats.
        program, at, stack = self.state
        boundary = (program[at:], stack, self.io.progress())
        return (*boundary, self._writer.accepted) if self._writer.accepted else boundary

    def step(self) -> None:
        if self.halted:
            return
        state, effect = _advance(self._core)
        if effect is not None:
            self._writer.write(self.io, effect)
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind source; each IO-bound construction owns fresh runtime state."""
    source = require_text_source(source, options, "underload")

    return RuntimePlan(partial(_Machine, source), partial(_execute, source))


def _execute(code: str, io: IO) -> CompletionReport:
    """Execute an Underload program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute an Underload program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
