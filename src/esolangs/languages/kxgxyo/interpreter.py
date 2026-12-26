"""Interpreter for kxgxyo.

A program is whitespace-separated lowercase instructions over one stack of
unbounded integers; ``#`` starts a comment to the end of the line.  Each
step runs one instruction; the run halts past the last one.

Syntax:
    ``k n``  push the decimal integer ``n``
    ``x``    pop two values, push their sum
    ``g``    duplicate the top
    ``y``    pop and print the value as a character
    ``o``    pop and discard
    ``a``    read one character and push its code
    ``z``    if the top is zero, jump past the matching ``r``
    ``r``    jump back to the matching ``z``, which tests again

Input/output:
    ``a`` reads one character; at EOF it pushes 0.  ``y`` writes one.

Errors:
    ProgramError: an unknown instruction, ``k`` without a decimal integer,
        or an unmatched ``z`` or ``r``.
    HaltError: a pop, duplicate or ``z`` on a stack too short, or ``y`` of
        a value outside Unicode.

Decisions:
    * ``z`` peeks: the page's loop ``k 3 z k 1 x r`` "checks the top stack
      value before each iteration", and its ``k 1 x`` adds to the 3, so a
      nonzero test leaves the value.  The zero case is unstated; it peeks
      too.  A generated shared program reads that zero only by an ``x``
      onto a reservoir zero, so it answers under either reading.  A
      generated tree or lookup needs the peek.
    * ``k`` takes an optional ``-``: the page says "integer"; decimal
      notation spells a negative one with a sign.
    * EOF pushes 0 (unstated; the registry's empty-input value).
    * ``y`` prints any Unicode code point, not only ASCII (unstated), and
      ``a`` pushes the code point of any character.
    * ``#`` starts a comment even inside a word: ``k 1#c`` is ``k 1``.
    * A short stack halts with an error: the page gives no default.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.runtime._drive import drive_until_repeat
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._source import native_text_source
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer
from esolangs.runtime.source_hints import syntax_error

_TOKEN = re.compile(r"#[^\n]*|([^\s#]+)")
_NUMBER = re.compile(r"-?[0-9]+")
_OPS = frozenset("kxgyoazr")
#: Values each instruction needs on the stack.
_NEEDS = {"x": 2, "g": 1, "y": 1, "o": 1, "z": 1}

#: Index of the current instruction, the stack, and its depth.
type _Core = tuple[int, Stack[int], int]


class _Image(NamedTuple):
    """Parsed instructions, their arguments, source offsets and loop partners."""

    ops: str
    args: tuple[int, ...]
    offsets: tuple[int, ...]
    jumps: Mapping[int, int]
    length: int


def _parse(code: str) -> _Image:
    """Split the source into instructions and match each ``z`` with its ``r``."""
    words = [(m.group(1), m.start()) for m in _TOKEN.finditer(code) if m.group(1)]
    ops: list[str] = []
    args: list[int] = []
    offsets: list[int] = []
    jumps: dict[int, int] = {}
    opened: list[int] = []
    i = 0
    while i < len(words):
        word, offset = words[i]
        if word not in _OPS:
            raise syntax_error(
                f"unknown instruction {word!r} at offset {offset}",
                "use k x g y o a z r, lowercase, separated by whitespace",
            )
        arg = 0
        if word == "k":
            i += 1
            if i == len(words) or not _NUMBER.fullmatch(words[i][0]):
                raise syntax_error(
                    f"'k' at offset {offset} needs a decimal integer",
                    "write the number after k, e.g. k 48",
                )
            arg = int(words[i][0])
        elif word == "z":
            opened.append(len(ops))
        elif word == "r":
            if not opened:
                raise syntax_error(
                    f"unmatched 'r' at offset {offset}", "open the loop with z"
                )
            start = opened.pop()
            jumps[start], jumps[len(ops)] = len(ops), start
        ops.append(word)
        args.append(arg)
        offsets.append(offset)
        i += 1
    if opened:
        raise syntax_error(
            f"unmatched 'z' at offset {offsets[opened[-1]]}", "close the loop with r"
        )
    return _Image(
        "".join(ops), tuple(args), tuple(offsets), MappingProxyType(jumps), len(code)
    )


def _advance(
    state: _Core, image: _Image, byte: int | None = None
) -> tuple[_Core, str | None]:
    """Return the state after one instruction, and the character it prints.

    Pure; the shell has already checked the stack depth and read ``byte``.
    """
    ind, stk, depth = state
    op = image.ops[ind]
    out = None
    nxt = ind + 1
    if op == "k":
        stk, depth = (image.args[ind], stk), depth + 1
    elif op == "x":
        assert stk is not None
        assert stk[1] is not None
        stk, depth = (stk[1][0] + stk[0], stk[1][1]), depth - 1
    elif op == "g":
        assert stk is not None
        stk, depth = (stk[0], stk), depth + 1
    elif op == "y":
        assert stk is not None
        out, stk, depth = chr(stk[0]), stk[1], depth - 1
    elif op == "o":
        assert stk is not None
        stk, depth = stk[1], depth - 1
    elif op == "a":
        stk, depth = (0 if byte is None else byte, stk), depth + 1
    elif op == "z":
        assert stk is not None
        if stk[0] == 0:
            nxt = image.jumps[ind] + 1
    else:  # "r"
        nxt = image.jumps[ind]
    return (nxt, stk, depth), out


_WORKSPACE_MODEL = WorkspaceModel("kxgxyo-v1", ("instruction", "stack", "input_cursor"))


class _Machine:
    """A kxgxyo run: the instruction index and an immutable linked stack."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.image = _parse(code) if isinstance(code, str) else code
        self.io = io
        self._core: _Core = (0, None, 0)
        self._writer = _BufferedOutput()
        #: ``repeat_key``'s numbers: by (top, number below), and by cell.  The
        #: second keeps each cell, so its ``id`` is not reused.
        self._numbers: dict[tuple[int, int], int] = {}
        self._numbered: dict[int, tuple[Stack[int], int]] = {}

    @property
    def halted(self) -> bool:
        return self._core[0] >= len(self.image.ops)

    @property
    def ip(self) -> int:
        """The source offset of the next instruction."""
        ind = self._core[0]
        offsets = self.image.offsets
        return offsets[ind] if ind < len(offsets) else self.image.length

    @property
    def stack(self) -> list[int]:
        """The stack, bottom first."""
        return list(values(self._core[1]))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage."""
        ind, stk, _ = self._core
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=WorkspaceVariant("pending_output", (ind, accepted))
            if accepted
            else ind,
            stack=values(stk),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        ind, stk, _ = self._core
        return self._writer.snapshot((ind, values(stk), self.io.progress()))

    def repeat_key(self) -> tuple[object, ...]:
        """Return a key equal exactly when :meth:`snapshot` is, without the copy.

        Equal stacks get one number.  Only cells built since the last call are
        numbered, so a key a step costs O(1) amortized, not the stack's depth.
        """
        ind, stk, _ = self._core
        fresh = []
        while stk is not None and id(stk) not in self._numbered:
            fresh.append(stk)
            stk = stk[1]
        number = 0 if stk is None else self._numbered[id(stk)][1]
        for cell in reversed(fresh):
            number = self._numbers.setdefault((cell[0], number), len(self._numbers) + 1)
            self._numbered[id(cell)] = cell, number
        return ind, number, self.io.progress(), self._writer.accepted

    def step(self) -> None:
        """Run one instruction; reads, writes and stack checks happen here."""
        if self.halted:
            return
        ind, stk, depth = self._core
        op = self.image.ops[ind]
        need = _NEEDS.get(op, 0)
        if depth < need:
            raise HaltError(
                f"{op!r} at offset {self.ip} needs {need} value(s) and the "
                f"stack holds {depth}",
                hint="push enough values first",
            )
        if op == "y" and stk is not None and not 0 <= stk[0] <= 0x10FFFF:
            raise HaltError(
                f"'y' cannot print {format_integer(stk[0])} as a character",
                hint="keep printed values between 0 and 0x10FFFF",
            )
        byte = None
        if op == "a":
            try:
                byte = self.io.input_char()
            except EOFError:
                byte = 0
        state, out = _advance(self._core, self.image, byte)
        if out is not None:
            self._writer.write(self.io, out, first=lambda: self.io.print_char(out))
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Share parsed source across runs with fresh machine state."""
    source = require_text_source(source, options, "kxgxyo")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run to a halt or the first exact repeat, where a stepped run ends too."""
    machine = _Machine(code, io)
    return drive_until_repeat(machine, key=machine.repeat_key)


def run(code: str, io: IO) -> None:
    """Run a kxgxyo program to a halt or an exact repeat."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run, loader=native_text_source)
