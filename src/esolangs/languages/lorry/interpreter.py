"""Interpreter for Lorry.

A head (the lorry) with a fuel tank walks a one-sided tape of natural
depots.  Depot 0 always holds infinite fuel; the others start at the
inputs, then 0.  Moving and entering or repeating a loop each burn one unit
of fuel and are skipped on an empty tank, the only conditional.  The run
halts at the end of the source.

Syntax:
    ``>``  with fuel, move right, burning one
    ``<``  with fuel and not at depot 0, move left, burning one
    ``+``  with fuel, move one unit from the tank to the depot
    ``-``  if the depot is not empty, move one unit from it to the tank
    ``[``  on an empty tank, jump past the matching ``]``; else burn one
    ``]``  with fuel, burn one and resume just after the matching ``[``

Input/output:
    Input is whitespace-separated naturals, the initial depots 1, 2, ...;
    absent depots are 0.  At halt the depots from 1 through the last one
    allocated (an input or a depot the lorry reached), at least depot 1,
    print space-separated on one line, with no newline after it: the page
    gives no output format, and an answer has no whitespace around it
    (docs/limitations.md).

Errors:
    ProgramError: A character other than a command, whitespace included, or
    an unmatched bracket; raised as ValueError.
    HaltError: An input token that is not a natural.

Decisions:
    * ``]`` resumes after its ``[`` without re-testing it: the page's
      ``-[----->>-<+<]->-<`` gives x+y in depot 1 for every x, y < 5 this
      way, while re-executing ``[`` gets 20 of those 25 pairs wrong.
    * ``+`` and ``-`` on depot 0 leave it infinite: it "(always)" holds
      infinite fuel.
    * Whitespace is rejected like any other character: the page says "A
      valid lorry program is any finite string consisting of the characters
      > < + - [ ]", so programs never wrap.
    * The page outputs "the (first few)" depots; this prints every
      allocated depot from 1 on, so the first is always present.
    * The input is "a sequence of non-negative integers" with no text
      format; it is whitespace-separated decimal tokens.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import HaltError, ProgramError
from esolangs.languages.lorry.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.brackets import match_brackets
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer

_COMMANDS = frozenset("<>+-[]")

#: Cursor, depot index, tank, depots left (nearest first), current depot,
#: depots right (nearest first), dumped.  Depot 0's slot holds 0: its fuel
#: is infinite and never stored.
type _Core = tuple[int, int, int, Stack[int], int, Stack[int], bool]

_WORKSPACE_MODEL = WorkspaceModel(
    "lorry-v1", ("instruction", "pointer", "tank", "tape", "dumped")
)


def _render(left: Stack[int], cell: int, right: Stack[int]) -> str:
    """Print depots 1.. of the allocated tape, at least depot 1."""
    tape = (*values(left), cell, *reversed(values(right)))[1:] or (0,)
    return " ".join(map(format_integer, tape))


def _advance(
    state: _Core, code: str, brackets: Mapping[int, int]
) -> tuple[_Core, str | None]:
    """Return the state after one command, and the final dump at halt."""
    ind, pos, tank, left, cell, right, dumped = state
    if ind >= len(code):
        if dumped:
            return state, None
        return (ind, pos, tank, left, cell, right, True), _render(left, cell, right)
    c = code[ind]
    if c == ">":
        if tank:
            tank -= 1
            pos += 1
            left = cell, left
            cell, right = right if right is not None else (0, None)
    elif c == "<":
        if tank and left is not None:
            tank -= 1
            pos -= 1
            right = cell, right
            cell, left = left
    elif c == "+":
        if tank:
            tank -= 1
            if pos:
                cell += 1
    elif c == "-":
        if not pos:
            tank += 1
        elif cell:
            tank += 1
            cell -= 1
    elif c == "[":
        if tank:
            tank -= 1
        else:
            ind = brackets[ind]
    elif c == "]" and tank:
        tank -= 1
        ind = brackets[ind]
    return (ind + 1, pos, tank, left, cell, right, dumped), None


def _read_depots(text: str) -> tuple[int, ...]:
    """Parse the input naturals, depot 1 first."""
    depots = []
    for token in text.split():
        if not token.isdecimal() or not token.isascii():
            raise HaltError(
                f"Lorry input {token!r} is not a natural number",
                hint="give whitespace-separated naturals, depot 1 first",
            )
        depots.append(parse_integer(token))
    return tuple(depots)


type _SourceImage = tuple[str, Mapping[int, int]]


def _prepare_source(source: str) -> _SourceImage:
    code = source
    for i, c in enumerate(code):
        if c not in _COMMANDS:
            raise ProgramError(
                f"Lorry has no command {c!r} (position {i}); "
                "a Lorry program uses only > < + - [ ]"
            )
    return code, MappingProxyType(match_brackets(code))


class _Machine:
    """A lorry, its tank and the depots, as one immutable core per step."""

    completion = CAPABILITIES.completion
    eof_is_a_value = True

    def __init__(self, code: str | _SourceImage, io: IO) -> None:
        self.code, self.brackets = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.io = io
        self._writer = _BufferedOutput()
        self.size = len(self.code)
        # The input is the initial tape, not a command's read.
        inputs = _read_depots(io.input_all())
        self._core: _Core = (0, 0, 0, None, 0, from_values(reversed(inputs)), False)

    @property
    def halted(self) -> bool:
        return self._core[0] >= self.size

    @property
    def ip(self) -> int:
        return self._core[0]

    @property
    def ptr(self) -> int:
        return self._core[1]

    @property
    def tank(self) -> int:
        return self._core[2]

    @property
    def tape(self) -> tuple[int, ...]:
        _, _, _, left, cell, right, _ = self._core
        return (*values(left), cell, *reversed(values(right)))

    @property
    def memory(self) -> list[int]:
        return list(self.tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture control, tank, the allocated tape and the output phase."""
        accepted = self._writer.accepted
        dumped = self._core[6]
        return _WORKSPACE_MODEL.capture(
            instruction=self._core[0],
            pointer=self._core[1],
            tank=self._core[2],
            tape=self.tape,
            dumped=(
                WorkspaceVariant("pending_output", (dumped, accepted))
                if accepted
                else dumped
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        ind, pos, tank, _, _, _, dumped = self._core
        boundary = (ind, pos, tank, self.tape, dumped)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        state, output = _advance(self._core, self.code, self.brackets)
        if output is not None:
            self._writer.write(self.io, output)
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain source and jump targets with fresh invocation state."""
    source = require_text_source(source, options, "lorry")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _SourceImage, io: IO) -> CompletionReport:
    """Execute ``code`` and print the depots at halt."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute ``code`` and print the depots at halt."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
