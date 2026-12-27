"""Interpreter for im a queue.

Syntax and execution:
    A program is a sequence of three instructions run left to right in an
    implicit infinite loop over one unbounded queue of bits, empty at first.
    ``1x`` enqueues ``x``; ``0x`` enqueues ``x`` if the first bit is 1, which
    stays; ``;`` removes the first bit.  A ``;`` on an empty queue halts.

Input/output:
    Nothing is read; the bit the last ``;`` removed prints at the halt, if any.

Errors:
    ProgramError: a character outside ``01;`` (whitespace is ignored); a
    ``0`` or ``1`` with no bit after it.

Decisions:
    * The page gives no I/O and the queue is always empty at the halt, so the
      answer is the last bit removed, as for Bitwise Cyclic Tag.
    * ``0x`` on an empty queue enqueues nothing: no first bit is 1.
    * A program with no instruction halts at once; its loop has no step to run.
    * Whitespace is ignored anywhere, even inside an instruction.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from typing import Any

from esolangs.languages.im_a_queue.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.source_hints import syntax_error

#: Each instruction as written, and its source offset.
type _Image = tuple[tuple[str, ...], tuple[int, ...]]


def _parse(code: str) -> _Image:
    """Return the instructions and where each starts in the source."""
    program: list[str] = []
    starts: list[int] = []
    kind = ""
    for at, char in enumerate(code):
        if char.isspace():
            continue
        if kind and char in "01":
            program.append(kind + char)
            kind = ""
            continue
        if kind or char not in "01;":
            raise syntax_error(
                f"{char!r} at {at} is not an im a queue "
                + ("bit" if kind else "instruction"),
                "use 1x, 0x and ; where x is 0 or 1; for example 11;;",
            )
        starts.append(at)
        if char == ";":
            program.append(char)
        else:
            kind = char
    if kind:
        raise syntax_error(
            f"the last {kind!r} has no bit to enqueue",
            "end the program with 1x, 0x or ; where x is 0 or 1",
        )
    return tuple(program), tuple(starts)


# The queue is not threaded through: copying it for every append would make a
# linear run quadratic, so the shell applies the effect.
def _advance(
    position: int, program: tuple[str, ...], first: str | None
) -> tuple[int, str | None]:
    """Return the next position, and the bit to enqueue.

    Pure; ``first`` is the first bit, or None for an empty queue.
    """
    op = program[position]
    fires = op[0] == "1" or (op[0] == "0" and first == "1")
    return (position + 1) % len(program), op[1] if fires else None


_WORKSPACE_MODEL = WorkspaceModel(
    "im-a-queue-v1", ("instruction", "queue", "answer", "halted", "input_cursor")
)


class _Machine:
    """Per-run state: the position, the queue and the last bit removed."""

    completion = CAPABILITIES.completion

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Allocate a fresh queue for literal or prepared source."""
        self.io = io
        self.program, self.offsets = _parse(code) if isinstance(code, str) else code
        self.data: deque[str] = deque()
        self.answer: str | None = None
        self.position = 0
        self.halted = not self.program

    @property
    def live(self) -> str:
        """The queue, first bit first."""
        return "".join(self.data)

    @property
    def ip(self) -> int | None:
        """The source offset of the next instruction, if there is one."""
        return self.offsets[self.position] if self.program else None

    @property
    def memory(self) -> list[int]:
        """The queue, first bit first."""
        return [int(bit) for bit in self.data]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and storage."""
        return _WORKSPACE_MODEL.capture(
            instruction=self.position,
            queue=self.live,
            answer=self.answer,
            halted=self.halted,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        return (
            self.position,
            self.live,
            self.answer,
            self.halted,
            self.io.progress(),
        )

    def step(self) -> None:
        """Execute one instruction, printing the answer at the halt."""
        if self.halted:
            return
        data = self.data
        removes = self.program[self.position] == ";"
        if removes and not data:
            if self.answer is not None:
                self.io.print_char(self.answer)
            self.halted = True
            return
        self.position, append = _advance(
            self.position, self.program, data[0] if data else None
        )
        if removes:
            self.answer = data.popleft()
        elif append is not None:
            data.append(append)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind fresh machines after shared source and option preparation."""
    source = require_text_source(source, options, "im a queue")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a program, printing the last bit removed."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a program, printing the last bit removed."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
