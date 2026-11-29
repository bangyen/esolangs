r"""Interpreter for StrML.

SirBrahms's 2026 String Modification Language (rev. 179266).  A program
transforms a mutable base string, reading an immutable input string; each
has its own index, both starting at 0.  The source's first line is the base,
verbatim; the rest is the Actions.  Each step runs one instruction;
``;`` or the end of the Actions halts, and the final base prints.

Commands:
    ``>`` ``<``, input ``,`` and the backtick: move the index right/left.
    A base move past either end extends the base with ``'0'``.
    ``^`` ``$``, input ``@`` ``/``: index to the first/last character.
    ``X?``, input ``X!``: skip the next instruction if the character is X.
    ``X``: write X; a null cuts the base to the index, which drops by one.
    ``_``: write the input's character; ``+`` ``-``: shift the code point.
    ``{...}``: one instruction.  ``X[...]``: run X, then the body, until X
    skips the body; an X that cannot skip loops forever.
    ``\`` makes the next character literal; ``\d`` is code point ``d``.

Input/output:
    The whole input, verbatim, is the input string; it is read when the run
    starts.  An index outside a string reads the null character.

Errors:
    ProgramError: a source with no base line, a null in the base, a
    stray ``?``, ``!``, ``]`` or ``}``, an unclosed group, a test with no
    instruction after it, a test of an unescaped instruction character, and
    a trailing backslash.
    HaltError: a write with no base character under the index, and ``+``
    past the last code point.

Decisions:
    * The page gives programs a base but no place for it in the source;
      it is the first line, less one trailing carriage return.  A base
      with a newline is built by the Actions, which can write one.
    * One trailing newline after the Actions is a file terminator, not a
      write; an escaped one is a write.
    * A test is one instruction: it skips the next one, which may be a
      group, a loop or another test.  A test with nothing after it in its
      sequence is refused rather than guessed.
    * ``X[`` takes any instruction as X.  The page says a non-test X "still
      gets executed" and loops forever, so it runs each round.
    * The comparison example's ``_?`` tests an unescaped instruction
      character; its meaning is unstated, so it is refused.
    * Reads outside the input give null, as the page says for an index past
      the end; a negative input index reads null too.  A base index outside
      the base also reads null, as the comparison example's ``$/\0?``
      reads past an emptied base.
    * Every write of a null cuts, whether from ``\0``, ``_`` past the input
      or ``-`` from code point 1.  A write needs a base character under the
      index: the page defines substitution only.
    * ``>`` from an emptied base (index -1 or 0) extends it to ``'0'`` at 0,
      and ``<`` at or before the first character prepends one.
    * The truth machine and concatenation examples pass; the truth machine
      on a nonzero base never halts, as stated.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.strml.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import (
    WorkspaceModel,
    WorkspaceSnapshot,
    WorkspaceVariant,
)
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

_NULL = "\0"
#: Characters with an instruction meaning; ``\\`` makes one literal.
_SPECIAL = frozenset("><^$`,@/_+-{}[];?!\\")
_DIGITS = frozenset("0123456789")
#: Index moves: base or input string, and the move.
_MOVES = {
    ">": ("base", "right"),
    "<": ("base", "left"),
    "^": ("base", "first"),
    "$": ("base", "last"),
    "`": ("input", "right"),
    ",": ("input", "left"),
    "@": ("input", "first"),
    "/": ("input", "last"),
}

#: An instruction: ``("move", string, how)``, ``("test", string, char,
#: skip)``, ``("go", target)``, ``("put", char)``, ``("copy",)``,
#: ``("shift", delta)`` or ``("halt",)``.
type _Op = tuple[Any, ...]
#: ``(pc, base index, input index)``.
type _State = tuple[int, int, int]
#: What the shell does to the base: ``None``, ``("put", char)`` at the
#: old index, ``("append",)`` or ``("prepend",)``.
type _Edit = tuple[str, ...] | None


def _tokens(actions: str) -> list[tuple[str, bool, int]]:
    """Split Actions into ``(char, escaped, offset)``."""
    out = []
    i = 0
    while i < len(actions):
        char = actions[i]
        if char == "\\":
            if i + 1 == len(actions):
                raise syntax_error(
                    "a StrML backslash escapes nothing at the end",
                    "write the character to escape after the backslash",
                )
            literal = actions[i + 1]
            out.append((chr(int(literal)) if literal in _DIGITS else literal, True, i))
            i += 2
        else:
            out.append((char, False, i))
            i += 1
    return out


class _Parser:
    """Compile tokens to flat code: tests and loops become jumps."""

    def __init__(self, tokens: list[tuple[str, bool, int]], start: int) -> None:
        self.tokens = tokens
        self.start = start
        self.at = 0
        self.code: list[_Op] = []
        self.offsets: list[int] = []

    def _closer(self) -> str | None:
        """The unescaped ``]`` or ``}`` under the cursor, else ``None``."""
        if self.at == len(self.tokens):
            return None
        char, escaped, _ = self.tokens[self.at]
        return char if not escaped and char in "]}" else None

    def _is(self, char: str) -> bool:
        if self.at == len(self.tokens):
            return False
        token = self.tokens[self.at]
        return not token[1] and token[0] == char

    def _emit(self, op: _Op, offset: int) -> int:
        self.code.append(op)
        self.offsets.append(self.start + offset)
        return len(self.code) - 1

    def sequence(self, close: str | None) -> None:
        """Compile instructions up to ``close`` (consumed) or the end.

        A test settles its skip once the next instruction is compiled.
        """
        waiting = None
        while self.at < len(self.tokens) and self._closer() is None:
            test = self._unit()
            if waiting is not None:
                self._settle(waiting)
            waiting = test
        found = self._closer()
        if found != close:
            raise syntax_error(
                f"StrML {found!r} closes nothing"
                if found
                else f"a StrML group is missing its {close!r}",
                "balance every '{' with '}' and every '[' with ']'",
            )
        if close is not None:
            self.at += 1

    def _unit(self) -> int | None:
        """Compile one instruction and any loops it heads; return a bare test."""
        head = len(self.code)
        test = self._atom()
        while self._is("["):
            self.at += 1
            self.sequence("]")
            self._emit(("go", head), self.tokens[self.at - 1][2])
            if test is not None:
                self._settle(test)
            test = None
        return test

    def _settle(self, index: int) -> None:
        _, string, char, _skip = self.code[index]
        self.code[index] = ("test", string, char, len(self.code))

    def _atom(self) -> int | None:
        """Compile one atom; return its index when it is a test."""
        char, escaped, offset = self.tokens[self.at]
        self.at += 1
        if not escaped and char == "{":
            self.sequence("}")
            return None
        if not escaped and char in "?!":
            raise syntax_error(
                f"StrML {char!r} at {offset} has no character to test",
                "write the character before it, for example 0?",
            )
        if self._is("?") or self._is("!"):
            if not escaped and char in _SPECIAL:
                raise syntax_error(
                    f"StrML test of the instruction {char!r} is ambiguous",
                    f"escape it to test the character: \\{char}",
                )
            string = "base" if self._is("?") else "input"
            self.at += 1
            if self.at == len(self.tokens) or self._closer() is not None:
                raise syntax_error(
                    f"StrML test at {offset} has no instruction to skip",
                    "follow every test with the instruction it may skip",
                )
            return self._emit(("test", string, char, -1), offset)
        if escaped or char not in _SPECIAL:
            self._emit(("put", char), offset)
        elif char in _MOVES:
            self._emit(("move", *_MOVES[char]), offset)
        elif char == "_":
            self._emit(("copy",), offset)
        elif char in "+-":
            self._emit(("shift", 1 if char == "+" else -1), offset)
        elif char == ";":
            self._emit(("halt",), offset)
        else:  # "[" with no instruction before it
            raise syntax_error(
                f"StrML {char!r} at {offset} follows no instruction",
                "write the loop's test before '[', for example 0?[...]",
            )
        return None


def _parse(source: str) -> tuple[str, tuple[_Op, ...], tuple[int, ...]]:
    """Return the base, the flat code and each instruction's source offset."""
    header, newline, actions = source.partition("\n")
    base = header.removesuffix("\r")
    if not newline or _NULL in base:
        raise syntax_error(
            "a StrML program starts with its base line",
            "write the base on the first line, then the Actions",
        )
    actions = actions.removesuffix("\n").removesuffix("\r")
    parser = _Parser(_tokens(actions), len(header) + 1)
    parser.sequence(None)
    return base, tuple(parser.code), (*parser.offsets, len(source))


def _advance(
    state: _State, code: tuple[_Op, ...], here: str, size: int, read: str, length: int
) -> tuple[_State, _Edit]:
    """Return the state after one instruction and the edit to the base.

    Pure: ``here`` and ``read`` are the characters under the two indices
    (null outside), ``size`` and ``length`` the two strings' lengths.
    """
    pc, at, cursor = state
    op = code[pc]
    kind = op[0]
    if kind == "test":
        _, string, char, skip = op
        got = here if string == "base" else read
        return (skip if got == char else pc + 1, at, cursor), None
    if kind == "go":
        return (op[1], at, cursor), None
    if kind == "halt":
        return (len(code), at, cursor), None
    if kind == "move":
        _, string, how = op
        if string == "input":
            moved = {"right": cursor + 1, "left": cursor - 1, "first": 0}
            return (pc + 1, at, moved.get(how, length - 1)), None
        if how == "right":
            at = min(at + 1, size)
            return (pc + 1, at, cursor), ("append",) if at == size else None
        if how == "left":
            if at > 0:
                return (pc + 1, at - 1, cursor), None
            return (pc + 1, 0, cursor), ("prepend",)
        return (pc + 1, 0 if how == "first" else size - 1, cursor), None
    if not 0 <= at < size:
        raise HaltError(
            f"StrML write at base index {at} with no character there",
            hint="move onto the base before writing; '>' extends it",
        )
    if kind == "put":
        value = op[1]
    elif kind == "copy":
        value = read
    else:
        point = ord(here) + op[1]
        if point > 0x10FFFF:
            raise HaltError(
                "StrML '+' past the last code point", hint="write a lower character"
            )
        value = chr(point)
    return (pc + 1, at - 1 if value == _NULL else at, cursor), ("put", value)


class _Base:
    """A string growing at both ends: ``front`` reversed, then ``back``."""

    def __init__(self, text: str) -> None:
        self.front: list[str] = []
        self.back = list(text)

    def __len__(self) -> int:
        return len(self.front) + len(self.back)

    def at(self, index: int) -> str:
        """Return the character at ``index``, or null outside."""
        if not 0 <= index < len(self):
            return _NULL
        lead = len(self.front)
        return self.front[lead - 1 - index] if index < lead else self.back[index - lead]

    def put(self, index: int, char: str) -> None:
        """Write ``char`` at ``index``; a null cuts the string there."""
        lead = len(self.front)
        if char == _NULL:
            if index < lead:
                del self.front[: lead - index]
                self.back.clear()
            else:
                del self.back[index - lead :]
        elif index < lead:
            self.front[lead - 1 - index] = char
        else:
            self.back[index - lead] = char

    def text(self) -> str:
        return "".join(reversed(self.front)) + "".join(self.back)


_WORKSPACE_MODEL = WorkspaceModel("strml-v1", ("base", "indices", "rendered"))


class _Machine:
    """The compiled Actions, both strings and their indices."""

    def __init__(self, image: tuple[str, tuple[_Op, ...], tuple[int, ...]], io: IO):
        base, self.code, self.offsets = image
        self.io = io
        self.base = _Base(base)
        self.input = io.input_all()
        self.pc = self.at = self.cursor = 0
        self.halted = False
        self._writer = _BufferedOutput()

    @property
    def ip(self) -> int:
        """The source offset of the next instruction, or the source length."""
        return self.offsets[min(self.pc, len(self.code))]

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (self.pc, self.at, self.cursor, self.base.text(), self.halted)
        return self._writer.snapshot(boundary)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the base, the three indices and the halt state."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            base=self.base.text(),
            indices=(self.pc, self.at, self.cursor),
            rendered=(
                self.halted
                if accepted is None
                else WorkspaceVariant("pending_output", (accepted,))
            ),
        )

    def step(self) -> None:
        """Run one instruction; the step past the last one prints the base."""
        if self.halted:
            return
        if self.pc >= len(self.code):
            if isinstance(self.io, ScriptedIO):
                self._writer.write(self.io, self.base.text())
            else:
                self.io.print_str(self.base.text())
            self.halted = True
            return
        cursor = self.cursor
        read = self.input[cursor] if 0 <= cursor < len(self.input) else _NULL
        at = self.at
        (self.pc, self.at, self.cursor), edit = _advance(
            (self.pc, at, cursor),
            self.code,
            self.base.at(at),
            len(self.base),
            read,
            len(self.input),
        )
        if edit is None:
            return
        if edit[0] == "put":
            self.base.put(at, edit[1])
        elif edit[0] == "append":
            self.base.back.append("0")
        else:
            self.base.front.append("0")


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "strml")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(
    image: str | tuple[str, tuple[_Op, ...], tuple[int, ...]], io: IO
) -> CompletionReport:
    """Run source text or a parsed image on ``io``."""
    if isinstance(image, str):
        image = _parse(image)
    return drive(_Machine(image, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a StrML program on its input and print the final base."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
