"""Interpreter for Pilas.

A program is two lines, each driving its own stack with its own
instruction pointer.  The lines take turns: line one runs a command, then
line two, then line one again.  The run halts as soon as either pointer
passes the end of its line.

Syntax:
    ``0``-``9``  push the digit
    ``+``        pop a, then b; push b + a
    ``-``        pop a, then b; push b - a
    ``:``        duplicate the top
    ``~``        pop a value and push it onto the other line's stack
    ``{``        pop; nonzero jumps past the matching ``}`` (same line)
    ``}``        jump back to the matching ``{``, which pops again
    ``,``        push the next input byte
    ``.``        pop and print the value as a character
    other        a no-op that still takes its turn

Input/output:
    ``,`` reads one byte and ``.`` writes one character.

Errors:
    ProgramError: more than two lines, or an unmatched brace.
    InputExhaustedError: ``,`` at EOF.
    HaltError: a pop from an empty stack, or ``.`` of a value outside
    Unicode.

Decisions:
    * ``}`` jumps unconditionally to its ``{``, so the pop "at each
      iteration" happens at ``{`` only; the page's while-zero translation
      ``:~:{ ... :~:}`` balances either way.
    * A step is one line's command, not a pair, so the halt check between
      the two halves of a turn sees line one run off before line two runs.
    * A one-line program has an empty second line and halts at once; the
      page requires two lines but gives no error for one.
    * Values are unbounded signed integers; the page leaves the sign open.
    * An empty-stack pop halts with an error: the page gives no default.
    * ``}`` takes a turn, and the ``{`` it returns to takes the next.
    * ``,`` reads a character's code point where the page says "byte", as
      every character interface here; ``.`` prints any code point, where the
      page says ASCII.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.languages.pilas.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer
from esolangs.runtime.source_hints import syntax_error

#: Commands that pop, with how many values each needs.
_POPS = {"+": 2, "-": 2, ":": 1, "~": 1, "{": 1, ".": 1}


class _State(NamedTuple):
    """The two pointers, the two stacks, and whose turn it is."""

    ips: tuple[int, int]
    stks: tuple[tuple[int, ...], tuple[int, ...]]
    turn: int


type _Core = tuple[tuple[int, int], tuple[Stack[int], Stack[int]], int]
type _Jumps = tuple[Mapping[int, int], Mapping[int, int]]


class _Image(NamedTuple):
    lines: tuple[str, str]
    jumps: _Jumps


def _braces(line: str) -> Mapping[int, int]:
    """Map each brace to its partner, both ways, rejecting a stray one."""
    table: dict[int, int] = {}
    open_: list[int] = []
    for ind, char in enumerate(line):
        if char == "{":
            open_.append(ind)
        elif char == "}":
            if not open_:
                raise syntax_error("unmatched '}'", "open the loop with {")
            start = open_.pop()
            table[start], table[ind] = ind, start
    if open_:
        raise syntax_error("unmatched '{'", "close the loop with }")
    return MappingProxyType(table)


def _parse(code: str) -> _Image:
    """Retain both source lines and their matched braces."""
    lines = source_lines(code) or [""]
    if len(lines) > 2:
        raise syntax_error(
            f"{len(lines)} lines; Pilas programs have two",
            "join the extra lines into the two stack lines",
        )
    first, second = (*lines, "")[:2]
    return _Image((first, second), (_braces(first), _braces(second)))


def _advance(
    state: _Core,
    lines: tuple[str, str],
    jumps: _Jumps,
    byte: int | None = None,
) -> tuple[_Core, str | None]:
    """Return the state after the current line's command, and its output.

    Pure; the shell has already checked the stack depth and read ``byte``.
    """
    ips, stks, me = state
    ip, stk, other = ips[me], stks[me], stks[1 - me]
    char = lines[me][ip]
    out = None
    if char.isdigit() and char.isascii():
        stk = int(char), stk
    elif char in {"+", "-"}:
        assert stk is not None
        top, tail = stk
        assert tail is not None
        second, rest = tail
        stk = (second + top if char == "+" else second - top), rest
    elif char == ":":
        assert stk is not None
        stk = stk[0], stk
    elif char == "~":
        assert stk is not None
        other = stk[0], other
        stk = stk[1]
    elif char == "{":
        assert stk is not None
        if stk[0]:
            ip = jumps[me][ip]
        stk = stk[1]
    elif char == "}":
        ip = jumps[me][ip] - 1
    elif char == "," and byte is not None:
        stk = byte, stk
    elif char == ".":
        assert stk is not None
        out, stk = chr(stk[0]), stk[1]
    new_ips = (ip + 1, ips[1]) if me == 0 else (ips[0], ip + 1)
    new_stks = (stk, other) if me == 0 else (other, stk)
    return (new_ips, new_stks, 1 - me), out


_WORKSPACE_MODEL = WorkspaceModel(
    "pilas-v1", ("instruction_pointers", "stacks", "turn", "input_cursor")
)


class _Machine:
    """A Pilas run: both lines, rebound to a new ``_State`` per step."""

    # ``ip`` is one pointer per line, not a single place in the source.
    ip_shape = "opaque"

    def __init__(self, code: str | _Image, io: IO) -> None:
        image = _parse(code) if isinstance(code, str) else code
        self.lines, self.jumps = image
        self.io = io
        self._core: _Core = (0, 0), (None, None), 0
        self._writer = _BufferedOutput()

    @property
    def state(self) -> _State:
        ips, (first, second), turn = self._core
        return _State(ips, (values(first), values(second)), turn)

    @state.setter
    def state(self, state: _State) -> None:
        first, second = state.stks
        self._core = state.ips, (from_values(first), from_values(second)), state.turn

    @property
    def ip(self) -> tuple[int, int]:
        return self._core[0]

    @property
    def halted(self) -> bool:
        """Whether either pointer has passed the end of its line."""
        first, second = self._core[0]
        return first >= len(self.lines[0]) or second >= len(self.lines[1])

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction_pointers=self.ip,
            stacks=self.state.stks,
            turn=WorkspaceVariant("pending_output", (self._core[2], accepted))
            if accepted
            else self._core[2],
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (*self.state, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Run the current line's command; reads and writes happen here."""
        if self.halted:
            return
        ips, stks, me = self._core
        char = self.lines[me][ips[me]]
        stk = stks[me]
        need = _POPS.get(char, 0)
        if need and (stk is None or (need == 2 and stk[1] is None)):
            raise HaltError(
                f"{char!r} on line {me + 1} at column {ips[me]} needs "
                f"{_POPS[char]} value(s) and the stack holds {int(stk is not None)}",
                hint="push enough values before popping",
            )
        if char == "." and stk is not None and not 0 <= stk[0] <= 0x10FFFF:
            raise HaltError(
                f"'.' cannot print {format_integer(stk[0])} as a character",
                hint="keep printed values between 0 and 0x10FFFF",
            )
        byte = self.io.input_char() if char == "," else None
        state, out = _advance(self._core, self.lines, self.jumps, byte)
        if out is not None:
            self._writer.write(self.io, out, first=lambda: self.io.print_char(out))
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Share parsed source across runs with fresh machine state."""
    source = require_text_source(source, options, "pilas")

    image = _parse(source)

    def build(io: IO) -> _Machine:
        return _Machine(image, io)

    return RuntimePlan(build, lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a Pilas program until either line's pointer runs off its end."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Pilas program until either line's pointer runs off its end."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run, loader=native_text_source)
