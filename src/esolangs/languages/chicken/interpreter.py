r"""Interpreter for Chicken.

Torbjorn Soderstedt's 2013 one-word language.  A line holds ``chicken``
words; its count is an opcode.  One JavaScript-valued array is code, data and
stack at once: cell 0 is the array itself, cell 1 the whole input string,
then one cell per source line, one ``0`` (exit) pad, the first stack top,
and the working stack above it.  The stack top is the array end, so a pop
truncates the array and a push appends.  A step runs the cell at ``ip``
(which starts at 2); a run ends at an exit and prints the top of the stack.

Syntax:
    0 exit.  1 push ``"chicken"``.  2, 3, 4 add, subtract, multiply: pop
    ``a`` then ``b``, push ``b OP a``.  5 push ``b == a`` (loose).
    6 load: the next cell ``v`` (consumed) names the source ``cells[v]``;
    pop ``a``, push ``source[a]`` (0 names the array, 1 the input).
    7 store: pop address ``a``, then value ``v``; ``cells[a] = v``.
    8 jump: pop ``offset``, then ``cond``; if ``cond`` is truthy,
    ``ip += offset`` (``ip`` already past the jump).
    9 char: pop ``x``, push the string ``"&#x;"``.
    10+ push the number ``n - 10``.

Input/output:
    The whole of stdin is the input string, cell 1.  The output is the top of
    the stack at exit as a JavaScript string, with each ``&#<digits>;``
    replaced by that character.

Errors:
    ProgramError: a word other than ``chicken`` in a line.
    HaltError: the array used as a number, string or comparand; a
        non-integer jump offset; a store to a non-index address; a load
        from an ``undefined`` source.
    InterpreterLimitError: a store to an address past the cell limit.

Decisions:
    * Values follow JavaScript: numbers, strings, booleans, ``undefined``.
      ``+`` concatenates if either side is a string, else adds numbers;
      ``-`` and ``*`` coerce to numbers; ``==`` is loose; truthiness is
      JavaScript's (``"0"`` is truthy).  Integers are exact, not doubles.
      A string reads as a number only if it is blank (0) or a decimal
      integer; anything else (``"1.5"``, ``"0x10"``) is NaN.
    * The pad is a ``0``: the page's code segment "is automatically padded
      with a single EXIT instruction".  The original (torso.me chicken.js,
      2013) leaves that cell unwritten, so its first top is ``undefined``;
      the page decides.  The page's ``undefined`` example (push 7, load)
      and NaN example (push 8, load) both read cells past the stack, so
      they print the same under either pad, taking the newline before a
      ``</pre>`` as formatting: counted, it is a blank line that makes the
      NaN example load the pad and print 1.  The 99 Chickens example takes its
      count from cell 1.
    * A pop truncates the array; the original only moves its pointer, so a
      jump back into popped cells can run a stale value there.
    * Jump offsets count from the cell after the jump: the 99 Chickens loop
      (``push 0, push 23, sub, jump`` back to the loop head) needs it.
    * A source line ends at LF, CRLF or a lone CR (docs/limitations.md),
      and the text after the last one is a line even when empty: the page's
      "trailing newlines are significant, as an empty line will produce a 0
      opcode", and the original's parser.  So ``11 6 0`` is ``11\n6\n``
      (or ``11\n6\n\n``).
    * Words split on spaces; empty words
      (doubled, leading or trailing spaces) are ignored, and a tab is an
      error.
    * A falsy cell (0, ``undefined``, a hole, ``""``, ``false``, NaN)
      exits, as the original tests the opcode's truthiness; so does
      running off the array (a jump past the end or before the start).  A
      truthy non-opcode cell (a string) pushes ``cell - 10`` through the
      default arm.
    * Only decimal ``&#N;`` entities unescape (the original's replace);
      a code point outside Unicode or a surrogate raises ``HaltError``.
    * A load whose source is a number or boolean yields ``undefined`` (the
      Deadfish example indexes a cell holding 10 to get it).  A key that is
      not a non-negative integer or canonical integer string yields
      ``undefined`` too.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from math import isnan
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.chicken.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import normalize_line_endings
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import check_address, require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.source_hints import syntax_error


class _Self:
    """Cell 0: the array itself, which no operator may read as a value."""

    def __repr__(self) -> str:
        return "<stack>"


#: JavaScript ``undefined`` is ``None``: a hole, a read past the end, an
#: empty pop.
SELF = _Self()
NAN = float("nan")


@dataclass(frozen=True)
class _SnapshotSentinel:
    """Transport array identity and normalized NaN without native objects."""

    kind: str

    def __post_init__(self) -> None:
        if self.kind not in ("self", "nan"):
            raise ValueError("invalid Chicken snapshot sentinel")


SNAPSHOT_RECORDS = (_SnapshotSentinel,)
_SNAPSHOT_SELF = _SnapshotSentinel("self")
_SNAPSHOT_NAN = _SnapshotSentinel("nan")


def _snapshot_value(value: _Value) -> object:
    if value is SELF:
        return _SNAPSHOT_SELF
    if isinstance(value, float) and isnan(value):
        return _SNAPSHOT_NAN
    return value


#: A JavaScript value: int or NaN, bool, str, ``undefined``, or the array.
type _Value = int | float | bool | str | _Self | None

_INTEGER = re.compile(r"[+-]?[0-9]+")
_INDEX = re.compile(r"0|[1-9][0-9]*")
_ENTITY = re.compile(r"&#([0-9]+);")


def _number(value: _Value) -> int | float:
    """Return ``Number(value)``."""
    if isinstance(value, _Self):
        raise HaltError(
            "Chicken cannot use the stack array as a number",
            hint="use only numbers, strings and booleans as operands",
        )
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return 0
        return parse_integer(text) if _INTEGER.fullmatch(text) else NAN
    return NAN


def _text(value: _Value) -> str:
    """Return ``String(value)``."""
    if isinstance(value, _Self):
        raise HaltError(
            "Chicken cannot print or join the stack array",
            hint="use only numbers, strings and booleans as operands",
        )
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return "NaN"
    if type(value) is int:
        return format_integer(value)
    return "undefined" if value is None else str(value)


def _truthy(value: _Value) -> bool:
    if isinstance(value, float):
        return False  # the only float is NaN
    if value is None:
        return False
    return isinstance(value, _Self) or bool(value)


def _equal(left: _Value, right: _Value) -> bool:
    """Return ``left == right`` under JavaScript's loose equality."""
    if isinstance(left, _Self) or isinstance(right, _Self):
        if left is right:
            return True
        raise HaltError(
            "Chicken cannot compare the stack array with another value",
            hint="compare only numbers, strings and booleans",
        )
    if left is None or right is None:
        return left is right
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    return _number(left) == _number(right)


def _nan_once(value: int | float) -> int | float:
    """Return ``value``, with any NaN as the one ``NAN`` object.

    ``nan != nan``, and tuples compare equal only through identity, so a
    fresh NaN from ``NAN - 0`` made equal states snapshot unequal.
    """
    return NAN if isinstance(value, float) else value


def _advance(opcode: int, below: _Value, top: _Value) -> _Value:
    """Return the value opcode 2-5 or 9 pushes for ``below OP top``.

    Pure: ``below`` is the second-from-top operand, ``top`` the top one;
    char reads only ``top``.
    """
    if opcode == 2:
        if isinstance(below, str) or isinstance(top, str):
            return _text(below) + _text(top)
        return _nan_once(_number(below) + _number(top))
    if opcode == 3:
        return _nan_once(_number(below) - _number(top))
    if opcode == 4:
        return _nan_once(_number(below) * _number(top))
    if opcode == 5:
        return _equal(below, top)
    return "&#" + _text(top) + ";"


def _key(value: _Value) -> int | None:
    """Return the array index ``value`` names as a property key, or None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        return None
    if isinstance(value, str) and _INDEX.fullmatch(value):
        return parse_integer(value)
    return None


def _parse(code: str) -> list[int]:
    """Return one chicken count per line."""
    lines = normalize_line_endings(code).split("\n")
    counts = []
    for number, line in enumerate(lines, 1):
        words = line.split(" ")
        if any(word not in ("chicken", "") for word in words):
            raise syntax_error(
                f"Chicken line {number} holds something other than 'chicken'",
                "write only the word chicken, separated by spaces",
            )
        counts.append(words.count("chicken"))
    return counts


_WORKSPACE_MODEL = WorkspaceModel(
    "chicken-v2", ("instruction", "cells", "stopped", "input_cursor")
)


def _prepare_source(code: str) -> tuple[int, ...]:
    return tuple(_parse(code))


class _Machine:
    """The array, the instruction pointer, and the printed answer."""

    ip_shape = "opaque"
    #: The input is one string read whole, so a short one is a shorter string.
    eof_is_a_value = True

    def __init__(self, code: str | tuple[int, ...], io: IO) -> None:
        counts = _prepare_source(code) if isinstance(code, str) else code
        self.io = io
        self._writer = _BufferedOutput()
        self.cells: list[_Value] = [SELF, io.input_all(), *counts, 0]
        self.pointer = 2
        self.done = False

    @property
    def halted(self) -> bool:
        return self.done

    @property
    def ip(self) -> int:
        return self.pointer

    @property
    def stack(self) -> list[_Value]:
        """The working stack above the code, top last."""
        return list(self.cells)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of cycle grouping."""
        # The array reference stores no bits, but differs from undefined (None).
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=(
                WorkspaceVariant("pending_output", (self.pointer, accepted))
                if accepted
                else self.pointer
            ),
            cells=tuple(() if value is SELF else value for value in self.cells),
            stopped=self.done,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        boundary = (
            self.pointer,
            tuple(map(_snapshot_value, self.cells)),
            self.io.progress(),
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def _operand(self, depth: int) -> _Value:
        return self.cells[-depth] if len(self.cells) >= depth else None

    def _get(self, index: int | None, stop: int) -> _Value:
        if index is None or index >= stop:
            return None
        return self.cells[index]

    def _load(self) -> None:
        # Code and data share the stack, so both lookups see the operand popped.
        top = len(self.cells) - 1
        address = _key(self.cells[top])
        source = self._get(_key(self._get(self.pointer + 1, top)), top)
        if source is None:
            raise HaltError(
                "Chicken load from an undefined source",
                hint="name a source cell holding the array, a string or a number",
            )
        if isinstance(source, _Self):
            value = self._get(address, top)
        elif isinstance(source, str) and address is not None:
            value = source[address] if address < len(source) else None
        else:
            value = None
        self.cells[top] = value

    def _store(self) -> None:
        address, value = self.cells[-1], self._operand(2)
        index = _key(address)
        if index is None:
            raise HaltError(
                f"Chicken store to the non-index address {_text(address)}",
                hint="store to a non-negative integer address",
            )
        check_address(index, "Chicken")
        stop = max(0, len(self.cells) - 2)
        if index >= stop:
            tail: list[_Value] = [None] * (index + 1 - stop)
            tail[-1] = value
            self.cells[stop:] = tail
        else:
            del self.cells[stop:]
            self.cells[index] = value

    def _jump(self) -> int:
        offset = self.cells[-1]
        if not _truthy(self._operand(2)):
            offset = 0
        elif not isinstance(offset, int):
            raise HaltError(
                f"Chicken jump by the non-integer offset {_text(offset)}",
                hint="push an integer offset before jumping",
            )
        del self.cells[-2:]
        return offset

    def _exit(self) -> None:
        text = _text(self._operand(1))
        self._writer.write(self.io, _ENTITY.sub(_unescape, text))
        if self.cells:
            self.cells.pop()
        self.done = True

    def step(self) -> None:
        if self.done:
            return
        if not 0 <= self.pointer < len(self.cells):
            self._exit()  # an undefined opcode is falsy: the exit arm
            return
        cell = self.cells[self.pointer]
        pointer = self.pointer + 1
        if not _truthy(cell):
            self._exit()  # the original's exit arm is any falsy opcode
            self.pointer = pointer
            return
        if type(cell) is int and 1 <= cell <= 9:
            if cell == 1:
                self.cells.append("chicken")
            elif cell in (2, 3, 4, 5, 9):
                top = self.cells[-1]
                if cell == 9:
                    self.cells[-1] = _advance(cell, top, top)
                else:
                    value = _advance(cell, self._operand(2), top)
                    self.cells[-2:] = [value]
            elif cell == 6:
                self._load()
                pointer += 1
            elif cell == 7:
                self._store()
            else:
                pointer += self._jump()
        else:
            self.cells.append(_number(cell) - 10)
        self.pointer = pointer


def _unescape(match: re.Match[str]) -> str:
    code = parse_integer(match.group(1))
    if code > 0x10FFFF or 0xD800 <= code <= 0xDFFF:
        raise HaltError(
            f"Chicken cannot print the code point {format_integer(code)}",
            hint="use a code point in 0..0x10FFFF outside the surrogates",
        )
    return chr(code)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "chicken")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[int, ...], io: IO) -> CompletionReport:
    """Run Chicken: read the lines, execute from cell 2, print at exit."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run Chicken: read the lines, execute from cell 2, print at exit."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
