"""Interpreter for Smu, Zzo38's minimal Smurf over the string stack.

Syntax and execution:
    ``(...)`` pushes its nested contents; ``=`` pops a name and then a value and
    assigns; ``|`` pops a string and pushes its tail then its head (an empty
    string is just popped); ``+`` pops two names and pushes the second's value
    followed by the top's.  ``=`` and ``+`` with fewer than two strings, and
    ``|`` on an empty stack, do nothing.  Each run starts by pushing one input
    bit (``|`` 0, ``+`` 1, ``=`` at EOF) and ends by popping and outputting a
    string, then popping the next one as the program to run; the stack and
    variables carry over.  No string left halts.  The preprocessor drops ``&``
    comments to end of line and whitespace, then expands macros: a name (digits
    then one ASCII letter) opens a definition the first time and closes it the
    second; afterwards the name expands.  Other characters are ignored.

    Cost: each run scans its program once for top-level literals; ``|`` and
    ``+`` build Python strings, so each costs the length of what it builds.

Input/output:
    One input bit per run, bits riding bytes little-endian: each input byte
    supplies eight runs' bits, low bit first, and output bits pack low bit
    first into bytes, a partial byte padded with zeros at halt.  Each input
    character's code point is reduced modulo 256.  EOF is a value, ``=``, never an
    error.

Errors:
    ProgramError: Unbalanced parentheses in the source; a name inside a
        definition that is neither defined nor the open one; a definition
        left open.
    HaltError: Output of a string holding ``(`` or ``)`` (before any of it
        prints); an unbalanced next program (before it runs).

Decisions:
    * An unset variable reads as the empty string.  The wiki cat needs it: at
      EOF it looks up ``==``, never set, and runs the result as an empty
      program, which ends the run with nothing left to execute.
    * Bits ride bytes little-endian, so the wiki cat copies bytes.
    * Output ``=`` ("wait for more input unless EOF") prints nothing: input
      is a stream read one bit per run, so there is nothing to wait for.
    * Output of ``(`` or ``)`` is unspecified, so it halts.
    * Parentheses "must be nested correctly".
    * Inside a definition, a name neither defined nor the open one is an
      error ("you cannot define a macro inside of another macro"); a
      defined name expands there, as the page's ``g`` inside ``y``.  Digits
      not followed by a letter are ignored.
    * Input code points are reduced mod 256, and a partial output byte is
      zero-padded at the halt.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from functools import partial
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.smu.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.bits import flush_byte, put_bit, take_bit
from esolangs.runtime.brackets import unmatched
from esolangs.runtime.io import IO, _BufferedOutput

#: New program counter, strings popped, strings pushed, and an assignment.
type _Effect = tuple[int, int, tuple[str, ...], tuple[str, str] | None]

_PARENS = re.compile(r"[()]")
#: Commands and macro names; anything else, a lone digit run included, is dropped.
_TOKENS = re.compile(r"[()=|+]|[0-9]*[A-Za-z]")
_BITS = {"|": 0, "+": 1}


def preprocess(source: str) -> str:
    """Return ``source`` with comments, whitespace and macros expanded away."""
    text = "".join(re.sub(r"&[^\n]*", "", source).split())
    macros: dict[str, str] = {}
    out: list[str] = []
    body: list[str] = []
    defining = ""
    for token in _TOKENS.finditer(text):
        name = token.group()
        if name in "()=|+":
            (body if defining else out).append(name)
            continue
        if name in macros:
            (body if defining else out).append(macros[name])
        elif name == defining:
            macros[name], body, defining = "".join(body), [], ""
        elif defining:
            raise ValueError(f"Smu macro {name!r} defined inside macro {defining!r}")
        else:
            defining = name
    if defining:
        raise ValueError(f"Smu macro {defining!r} is never closed")
    return "".join(out)


def literals(code: str) -> dict[int, int]:
    """Map each top-level ``(`` to its ``)``; raise ValueError if unbalanced."""
    closes: dict[int, int] = {}
    depth = start = 0
    for match in _PARENS.finditer(code):
        at = match.start()
        if code[at] == "(":
            if not depth:
                start = at
            depth += 1
        elif not depth:
            raise unmatched(")", at, "open the string with '('")
        else:
            depth -= 1
            if not depth:
                closes[start] = at
    if depth:
        raise unmatched("(", start, "close the string with ')'")
    return closes


def _advance(
    code: str,
    pc: int,
    closes: Mapping[int, int],
    stack: Sequence[str],
    values: Mapping[str, str],
) -> _Effect:
    """Return one command's effect on the stack and variables; pure."""
    command = code[pc]
    if command == "(":
        end = closes[pc]
        return end + 1, 0, (code[pc + 1 : end],), None
    if command == "|":
        if not stack:
            return pc + 1, 0, (), None
        text = stack[-1]
        return pc + 1, 1, (text[1:], text[0]) if text else (), None
    if len(stack) < 2:
        return pc + 1, 0, (), None
    if command == "=":
        return pc + 1, 2, (), (stack[-1], stack[-2])
    joined = values.get(stack[-2], "") + values.get(stack[-1], "")
    return pc + 1, 2, (joined,), None


_WORKSPACE_MODEL = WorkspaceModel(
    "smu-v1",
    (
        "code",
        "instruction",
        "fresh",
        "stopped",
        "stack",
        "variables",
        "incoming",
        "remaining",
        "outgoing",
        "used",
        "input_cursor",
    ),
)


type _Image = tuple[str, Mapping[int, int]]


def _prepare_source(source: str) -> _Image:
    code = preprocess(source)
    return code, MappingProxyType(literals(code))


class _Machine:
    """One run's program and counter, the shared stack and variables, bit buffers."""

    eof_is_a_value = True

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.io = io
        self.code, self.closes = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.pc = 0
        # True reads the input bit. None means only next-program loading remains.
        self.fresh: bool | None = True
        self.done = False
        self._stack: list[str] = []
        self.values: dict[str, str] = {}
        self.incoming = self.remaining = self.outgoing = self.used = 0
        self._write_offset = 0
        self._writer = _BufferedOutput()

    @property
    def halted(self) -> bool:
        return self.done

    @property
    def ip(self) -> int:
        return self.pc

    @property
    def stack(self) -> list[object]:
        return list(self._stack)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        pending = self._pending_output()
        return _WORKSPACE_MODEL.capture(
            code=self.code,
            instruction=self.pc,
            fresh=self.fresh,
            stopped=self.done,
            stack=tuple(self._stack),
            variables=frozenset(self.values.items()),
            incoming=self.incoming,
            remaining=self.remaining,
            outgoing=self.outgoing,
            used=(
                self.used
                if pending is None
                else WorkspaceVariant("pending_output", (self.used, *pending))
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        boundary = (
            self.code,
            self.pc,
            self.fresh,
            self.done,
            tuple(self._stack),
            frozenset(self.values.items()),
            self.incoming,
            self.remaining,
            self.outgoing,
            self.used,
            self.io.progress(),
        )
        pending = self._pending_output()
        return boundary if pending is None else (*boundary, pending)

    def _pending_output(self) -> tuple[int, int] | None:
        accepted = self._writer.accepted or 0
        if self._write_offset or accepted:
            return self._write_offset, accepted
        return None

    def _read_bit(self) -> str:
        if not self.remaining:
            try:
                self.incoming = self.io.input_char() % 256
            except EOFError:
                return "="
            self.remaining = 8
        (self.incoming, self.remaining), bit = take_bit((self.incoming, self.remaining))
        return "|+"[bit]

    def _write(self, text: str) -> None:
        if not set(text) <= {"|", "+", "="}:
            raise HaltError(
                f"Smu cannot output {text!r}",
                hint="output strings may hold only | (0), + (1) and =",
            )
        for index, char in enumerate(text[self._write_offset :], self._write_offset):
            if char in _BITS:
                buffered, full = put_bit((self.outgoing, self.used), _BITS[char])
                if full is not None:
                    # Resume at the bit that filled the unwritten byte.
                    self._write_offset = index
                    self._print_byte(full)
                self.outgoing, self.used = buffered
        self._write_offset = 0

    def _print_byte(self, byte: int) -> None:
        output = chr(byte)
        self._writer.write(self.io, output, first=partial(self.io.print_char, output))

    def _end_run(self) -> None:
        """Output the top string and load the next one, or halt."""
        if self.fresh is not None and self._stack:
            self._write(self._stack[-1])
            self._stack.pop()
            self.fresh = None
        if not self._stack:
            full = flush_byte((self.outgoing, self.used))
            if full is not None:
                self._print_byte(full)
                self.outgoing = self.used = 0
            self.fresh = False
            self.done = True
            return
        code = self._stack[-1]
        try:
            closes = literals(code)
        except ValueError as error:
            raise HaltError(f"Smu program {code!r} is unbalanced: {error}") from None
        self._stack.pop()
        self.code, self.closes, self.pc, self.fresh = code, closes, 0, True

    def step(self) -> None:
        if self.done:
            return
        if self.fresh is True:
            self._stack.append(self._read_bit())
            self.fresh = False
        elif self.pc < len(self.code):
            self.pc, pops, pushes, assignment = _advance(
                self.code, self.pc, self.closes, self._stack, self.values
            )
            if pops:
                del self._stack[-pops:]
            self._stack.extend(pushes)
            if assignment is not None:
                self.values[assignment[0]] = assignment[1]
        else:
            self._end_run()


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain expanded source and literal boundaries for the initial run."""
    source = require_text_source(source, options, "Smu")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Execute a Smu program, one input bit per run."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute a Smu program, one input bit per run."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
