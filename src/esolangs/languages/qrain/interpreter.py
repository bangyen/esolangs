"""Interpreter for Qrain (esolangs.org oldid 207315).

A two-sided tape of unbounded bit queues and one output bit queue.  Any
character that is not a command is a comment and takes no step.

Syntax:
    ``>`` ``<``  move to the next queue right or left.
    ``+``        enqueue 1 on the current queue if its front bit equals the
                 output queue's front bit, else 0.
    ``-``        dequeue the current queue's front bit.
    ``.``        move up to eight bits from the front of the current queue to
                 the back of the output queue; if that holds eight or more
                 bits, dequeue eight and print them as a byte.
    ``,``        enqueue a byte's eight bits, low bit first; nothing at EOF.
    ``[`` ``]``  skip past the matching ``]`` when the front bit is 0; jump
                 back after the matching ``[`` when it is 1.

Input/output:
    Bits move least-significant first.  A read at EOF does nothing (the page
    since revision 207315; before, this read 0).  Bits in the output queue
    short of a byte are never printed.

Errors:
    ProgramError: unmatched brackets.
    HaltError: ``-`` on an empty queue.

Decisions:
    * An empty queue's front reads 0 (``+``, ``[``, ``]``); only ``-`` raises,
      as the page says.  ``.`` on an empty queue moves zero bits, "up to
      eight" allowing none.
    * One ``.`` prints at most one byte: it adds at most eight bits to an
      output queue holding at most seven.
    * The tape grows left as well as right, with no clamp.
    * ``,`` reads input as UTF-8, one byte a read ("Accept one byte of
      input"), as the page's implementation encodes its input; ``.`` writes
      the character of the byte's code, as that implementation's
      ``print(chr(byte))`` does.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from contextlib import suppress
from itertools import islice
from types import MappingProxyType
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.languages.qrain.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._snapshot import named_tuple_codec
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.brackets import match_brackets
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput


class _State(NamedTuple):
    pc: int
    ptr: int


SNAPSHOT_CODECS = (named_tuple_codec(_State, _State._make),)


def _advance(
    state: _State, command: str, front: int, brackets: Mapping[int, int]
) -> _State:
    """Advance control; the queues are shell effects."""
    pc, ptr = state
    if command == ">":
        ptr += 1
    elif command == "<":
        ptr -= 1
    elif (command == "[" and not front) or (command == "]" and front):
        pc = brackets[pc]
    # Skip the Python constructor wrapper.
    # [interpreter_ablations.speedup_adoption_20261103]
    return tuple.__new__(_State, (pc + 1, ptr))


_WORKSPACE_MODEL = WorkspaceModel(
    "qrain-v1", ("control", "queues", "output_bits", "input_cursor")
)


_COMMANDS = "<>+-.,[]"

#: Source, loop partners, and the comment-skipping table (``None`` when the
#: source has no comment).
type _SourceImage = tuple[str, Mapping[int, int], tuple[int, ...] | None]


def _prepare_source(code: str) -> _SourceImage:
    return (
        code,
        MappingProxyType(match_brackets(code)),
        next_commands(code, _COMMANDS),
    )


class _Machine:
    """The bit-queue tape and the output bit queue."""

    eof_is_a_value = False

    def __init__(self, code: str | _SourceImage, io: IO) -> None:
        self.code, self.brackets, self._skip = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.io = io
        start = 0 if self._skip is None else self._skip[0]
        self.state = tuple.__new__(_State, (start, 0))
        self.queues: dict[int, deque[int]] = {}
        self.out: deque[int] = deque()
        self.pending: tuple[int, ...] = ()  # UTF-8 bytes left of the last character
        self._writer = _BufferedOutput()

    @property
    def halted(self) -> bool:
        return self.state.pc >= len(self.code)

    @property
    def ip(self) -> int:
        return self.state.pc

    @property
    def ptr(self) -> int:
        return self.state.ptr

    @property
    def memory(self) -> list[int]:
        """The front bit of each queue from the leftmost used one to the pointer."""
        cells = {*self.queues, self.state.ptr, 0}
        return [
            self.queues[i][0] if self.queues.get(i) else 0
            for i in range(min(cells), max(cells) + 1)
        ]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        accepted = self._writer.accepted
        control = (self.state.pc, self.state.ptr)
        return _WORKSPACE_MODEL.capture(
            control=(
                control
                if not accepted
                else WorkspaceVariant("pending_output", (*control, accepted))
            ),
            queues=frozenset((i, tuple(q)) for i, q in self.queues.items() if q),
            output_bits=tuple(self.out),
            input_cursor=(
                self.io.progress()
                if not self.pending
                else WorkspaceVariant(
                    "pending_bytes", (self.io.progress(), self.pending)
                )
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        queues = tuple(sorted((i, tuple(q)) for i, q in self.queues.items() if q))
        boundary: tuple[object, ...] = (
            self.state,
            queues,
            tuple(self.out),
            self.io.progress(),
        )
        if self.pending:
            boundary = (*boundary, self.pending)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def _transfer(self, queue: deque[int]) -> None:
        moved = min(8, len(queue))
        if len(self.out) + moved < 8:
            self.out.extend(queue.popleft() for _ in range(moved))
            return

        # Keep both queues intact until the byte has been written.
        bits = (*self.out, *islice(queue, moved))
        char = chr(sum(bit << i for i, bit in enumerate(bits[:8])))
        if isinstance(self.io, ScriptedIO):
            self._writer.write(self.io, char, first=lambda: self.io.print_char(char))
        else:
            self.io.print_char(char)
        for _ in range(moved):
            queue.popleft()
        self.out.clear()
        self.out.extend(bits[8:])

    def step(self) -> None:
        if self.halted:
            return
        pc, ptr = self.state
        command = self.code[pc]
        queue = self.queues.setdefault(ptr, deque())
        front = queue[0] if queue else 0
        if command == "+":
            queue.append(int(front == (self.out[0] if self.out else 0)))
        elif command == "-":
            if not queue:
                raise HaltError(
                    "'-' on an empty queue",
                    hint="enqueue a bit with '+' or ',' before dequeuing",
                )
            queue.popleft()
        elif command == ".":
            self._transfer(queue)
        elif command == ",":
            if not self.pending:
                with suppress(EOFError):
                    self.pending = tuple(chr(self.io.input_char()).encode())
            if self.pending:
                byte, *rest = self.pending
                self.pending = tuple(rest)
                queue.extend((byte >> i) & 1 for i in range(8))
        state = _advance(self.state, command, front, self.brackets)
        if (skip := self._skip) is not None:
            state = tuple.__new__(_State, (skip[state.pc], state.ptr))
        self.state = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain source and jump targets with fresh invocation state."""
    source = require_text_source(source, options, "qrain")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _SourceImage, io: IO) -> CompletionReport:
    """Execute Qrain."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute Qrain."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
