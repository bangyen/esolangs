r"""Interpreter for Smallfuck.

Syntax and execution:
    ``*`` flips a bit, ``<>`` move, and ``[]`` loop; every other character is
    a comment, and takes no step.  The tape has one cell per command.
    Moving beyond either end halts.

Input/output:
    The page leaves I/O undefined but says "it is generally assumed that
    input is encoded in the initial state of the data storage, and that
    output must be decoded from the final state", so stdin is the initial
    tape: one character ``0`` or ``1`` a cell from cell 0, the rest zero, one
    trailing newline dropped.  At halt the whole final state prints: ``Tape:``
    and every cell in order, space-separated, the cell under the memory
    pointer in brackets, e.g. ``Tape: [0] 0 1``.

Errors:
    ProgramError: Unbalanced brackets.
    ArgumentError: An input character other than ``0`` and ``1``, or more
    input than the tape has cells.

Decisions:
    * The page makes the last cell implementation-defined; here the tape has a
      cell a command, so a comment adds none.
    * The dump is the tape and pointer, the state the page leaves for output
      to be "decoded from".  A run that walks off the right end leaves the
      pointer past the last cell, so a ``Pointer: <position>`` line follows
      the tape; one that walks off the left end leaves the pointer on cell 0.
      Generated programs end with the pointer on the answer.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import cache
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import ArgumentError
from esolangs.languages.smallfuck.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.brackets import match_brackets
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, _BufferedOutput, dump_text

type _State = tuple[int, int, tuple[int, ...], bool]


type _Core = tuple[int, int, int, bool]
_BITS = bytes.maketrans(b"01", bytes((0, 1)))


def _unpack(bits: int, width: int) -> tuple[int, ...]:
    if not bits:
        return (0,) * width
    return tuple(format(bits, f"0{width}b")[::-1].encode().translate(_BITS))


def _pack(tape: tuple[int, ...]) -> int:
    return int(
        bytes(reversed(tape)).translate(bytes.maketrans(bytes((0, 1)), b"01")) or b"0",
        2,
    )


def _dump(tape: int, width: int, ptr: int) -> str:
    """Return every cell in order with the pointer's cell bracketed."""
    cells = format(tape, f"0{width}b")[::-1] if width else ""
    marked = "".join(
        f" [{cell}]" if at == ptr else f" {cell}" for at, cell in enumerate(cells)
    )
    pointer = [] if ptr < width else [f"Pointer: {ptr}"]
    return dump_text(f"Tape:{marked}", *pointer)


def _advance(
    state: _State, code: str, brackets: Mapping[int, int]
) -> tuple[_State, str | None]:
    ind, ptr, tape, dumped = state
    (ind, ptr, bits, dumped), out = _advance_bits(
        (ind, ptr, _pack(tape), dumped),
        code,
        brackets,
        next_commands(code, _COMMANDS),
    )
    return (ind, ptr, _unpack(bits, len(tape)), dumped), out


def _advance_bits(
    state: _Core,
    code: str,
    brackets: Mapping[int, int],
    skip: tuple[int, ...] | None = None,
) -> tuple[_Core, str | None]:
    """Return the next immutable state and any final tape output.

    ``skip`` is the source's comment-skipping table: a comment takes no step.
    """
    ind, ptr, tape, dumped = state
    if ind >= len(code):
        if not dumped:
            return (ind, ptr, tape, True), _dump(tape, _width(code), ptr)
        return state, None
    command = code[ind]
    if command == "*":
        tape ^= 1 << ptr
    elif command == ">":
        ptr += 1
        if ptr >= _width(code):
            ind = len(code)
    elif command == "<":
        if ptr == 0:
            ind = len(code)
        else:
            ptr -= 1
    elif (command == "[" and not (tape >> ptr) & 1) or (
        command == "]" and (tape >> ptr) & 1
    ):
        ind = brackets[ind]
    ind += ind < len(code)
    return (ind if skip is None else skip[ind], ptr, tape, dumped), None


_WORKSPACE_MODEL = WorkspaceModel(
    "smallfuck-v2", ("instruction", "pointer", "tape", "dumped")
)


#: Source, loop partners, and the comment-skipping table (``None`` when the
#: source has no comment).
type _SourceImage = tuple[str, Mapping[int, int], tuple[int, ...] | None]

_COMMANDS = "*<>[]"


@cache
def _width(code: str) -> int:
    """Return the tape's cells: one a command (cached: every step asks)."""
    return sum(map(code.count, _COMMANDS))


def _prepare_source(code: str) -> _SourceImage:
    return (
        code,
        MappingProxyType(match_brackets(code)),
        next_commands(code, _COMMANDS),
    )


def _initial(text: str, width: int) -> int:
    """Return the tape stdin's ``text`` sets: a ``0`` or ``1`` a cell from cell 0."""
    text = text.removesuffix("\n")
    if text.strip("01"):
        raise ArgumentError(f"the tape reads 0 and 1, not {text.strip('01')[0]!r}")
    if len(text) > width:
        raise ArgumentError(f"{len(text)} input bits for a tape of {width} cells")
    return int(text[::-1] or "0", 2)


class _Machine:
    """A fixed binary tape and instruction pointer."""

    completion = CAPABILITIES.completion

    def __init__(self, code: str | _SourceImage, io: IO) -> None:
        self.code, self.brackets, self._skip = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.io = io
        self._writer = _BufferedOutput()
        self.size = len(self.code)
        self.width = _width(self.code)
        start = 0 if self._skip is None else self._skip[0]
        self._core: _Core = (start, 0, _initial(io.input_all(), self.width), False)
        self._flat_bits = -1
        self._flat: tuple[int, ...] = ()

    @property
    def state(self) -> _State:
        ind, ptr, _, dumped = self._core
        return ind, ptr, self.tape, dumped

    @state.setter
    def state(self, state: _State) -> None:
        ind, ptr, tape, dumped = state
        self._core = ind, ptr, _pack(tape), dumped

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
    def tape(self) -> tuple[int, ...]:
        bits = self._core[2]
        if bits != self._flat_bits:
            self._flat = _unpack(bits, self.width)
            self._flat_bits = bits
        return self._flat

    @property
    def memory(self) -> list[int]:
        return list(self.tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the logical tape, cursor, and native output phase."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=self._core[0],
            pointer=self._core[1],
            tape=self.tape,
            dumped=(
                WorkspaceVariant("pending_output", (self._core[3], accepted))
                if accepted
                else self._core[3]
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        ind, ptr, tape, _dumped = self.state
        boundary = (ind, ptr, tape)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        state, output = _advance_bits(self._core, self.code, self.brackets, self._skip)
        if output is not None:
            self._writer.write(self.io, output)
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain source and jump targets with fresh invocation state."""
    source = require_text_source(source, options, "smallfuck")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _SourceImage, io: IO) -> CompletionReport:
    """Execute ``code`` and print the final tape and pointer."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute ``code`` and print the final tape and pointer."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
