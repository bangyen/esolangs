"""Interpreter for 67tag.

Syntax:
    ``queue | program``: whitespace-separated decimal integers, a ``|``,
    then whitespace-separated instructions; without a ``|`` the whole source
    is the program and the queue starts empty.  An instruction is a decimal
    literal ``n`` (enqueue n) or ``/`` (dequeue n, skip the next n
    instructions).  The program runs left to right in an implicit infinite
    loop over one queue of unbounded nonnegative integers.

Execution:
    One step is one instruction position, a skipped one included, so every
    pass is exactly the program's length in steps.

Input/output:
    No I/O.  :func:`run` steps whole passes until the state at a pass start
    repeats (Brent's rule), then prints the whole state, one line a part:
    the queue, front first, space separated, then the instruction pointer
    and the pending skip, as ``Queue: 0 2``, ``Pointer: 0``, ``Skip: 0``.

Errors:
    ProgramError: more than one ``|``; a queue item that is not a decimal
    integer; an instruction that is neither ``/`` nor one; at run time,
    ``/`` on an empty queue or a skip running past the end of the program
    (raised as ValueError).

Decisions:
    * The page initializes the queue to "a specified sequence" and gives no
      syntax: it is written before the program, behind a ``|``.
    * An empty program is a pass that changes nothing, so its first boundary
      repeats and the starting queue prints (as A Painter Ant's empty loop).
    * The page has no I/O and no halt: the result is the queue at a repeated
      pass boundary, as for A Painter Ant.  The state there is the one
      Brent's rule compares: the queue, the page's "a queue", labelled
      ``Queue:``; the instruction pointer, ``Pointer:``, the program's
      position, 0 the first instruction; and the instructions still to
      skip, ``Skip:`` (the page's "skip n instructions").  The program is
      not printed: it never changes, so brackets cannot mark the pointer in
      it, and a ``Pointer:`` line does.  At a repeated boundary both are 0;
      the pointer's end position is not bound (an instruction pointer).
      Generated programs settle on the queue ``0`` (false) or ``1`` (true).
    * A skip that lands exactly on the end of the program ends the pass; it
      does not run past it.
    * A dequeue from an empty queue and a skip past the end are unstated
      (wrap, clamp or halt?) and raise; generated programs reach neither.
    * The page has no example program.
    * Which queue of a longer cycle prints depends on where Brent's rule
      meets it: ``0 1 | / 0 2`` ends on ``Queue: 0 2``, while ``0 2 | / 0 2``,
      the same cycle entered at its other member, ends on ``Queue: 2 0 2``.
"""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Mapping
from typing import Any, NamedTuple

from esolangs.exceptions import ProgramError
from esolangs.languages.six_seven_tag.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive_periodic
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

#: ``/`` is stored as -1; every literal is nonnegative.
_SLASH = -1
_DECIMAL = re.compile(r"[0-9]+")
_HINT = "write the queue, a |, then / and decimal literals; for example 1 | 0 /"

#: ``(ip, skip)``: the instruction position and the instructions still to skip.
type _State = tuple[int, int]
#: The next state, plus a literal to enqueue (``None``: none) and whether the
#: step dequeued.
type _Move = tuple[_State, int | None, bool]


def _dump(queue: deque[int], ip: int, skip: int) -> str:
    """Return the queue, front first, then the pointer and the pending skip."""
    items = "".join(f" {item}" for item in queue)
    return dump_text(f"Queue:{items}", f"Pointer: {ip}", f"Skip: {skip}")


class _Image(NamedTuple):
    queue: tuple[int, ...]
    program: tuple[int, ...]


def _parse(code: str) -> _Image:
    parts = code.split("|")
    if len(parts) > 2:
        raise syntax_error("67tag takes one | after the queue", _HINT)
    head, body = parts if len(parts) == 2 else ("", code)
    for word in head.split():
        if not _DECIMAL.fullmatch(word):
            raise syntax_error(f"queue item {word!r} is not a decimal integer", _HINT)
    program = []
    for word in body.split():
        if word == "/":
            program.append(_SLASH)
        elif _DECIMAL.fullmatch(word):
            program.append(int(word))
        else:
            raise syntax_error(f"unknown instruction {word!r}", _HINT)
    return _Image(tuple(int(w) for w in head.split()), tuple(program))


def _advance(state: _State, program: tuple[int, ...], front: int | None) -> _Move:
    """Return the state after one position, the literal to enqueue, and a dequeue.

    Pure: the queue's front arrives as ``front`` (``None`` on an empty queue).
    """
    ip, skip = state
    size = len(program)
    nxt = 0 if ip + 1 == size else ip + 1
    if skip:
        return (nxt, skip - 1), None, False
    instruction = program[ip]
    if instruction != _SLASH:
        return (nxt, 0), instruction, False
    if front is None:
        raise ProgramError("/ dequeued from an empty queue (unstated by the page)")
    if ip + 1 + front > size:
        raise ProgramError(
            f"/ at {ip} skips {front} past the end (unstated by the page)"
        )
    return (nxt, front), None, True


_WORKSPACE_MODEL = WorkspaceModel("67tag-v1", ("queue", "instruction", "skip"))


class _Machine:
    """Per-run 67tag state: the queue, the position and the pending skip.

    ``halted`` is always ``False``; :func:`run` stops it at a repeated pass
    boundary and the next ``step`` prints the state.
    """

    self_halts = False
    completion = CAPABILITIES.completion

    def __init__(self, code: str | _Image, io: IO | None = None) -> None:
        self.io = io if io is not None else IO()
        self._writer = _BufferedOutput()
        image = code if isinstance(code, _Image) else _parse(code)
        self.program = image.program
        self.queue: deque[int] = deque(image.queue)
        self.ip = 0
        self.skip = 0
        self._interrupted = False
        self._dumped = False

    @property
    def commands_per_pass(self) -> int:
        """Return the steps in one pass: the program's length."""
        return len(self.program)

    @property
    def halted(self) -> bool:
        """The implicit loop never halts; only a repeated state proves a loop."""
        return False

    @property
    def memory(self) -> list[int]:
        """The queue, front first."""
        return list(self.queue)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            queue=tuple(self.queue),
            instruction=WorkspaceVariant("pending_output", (self.ip, accepted))
            if accepted
            else self.ip,
            skip=self.skip,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        return self._writer.snapshot((tuple(self.queue), self.ip, self.skip))

    def interrupt(self) -> None:
        """Mark the run finished, so the next :meth:`step` prints the state."""
        self._interrupted = True

    def step(self) -> None:
        """Execute one position, or print the state once interrupted."""
        if self._interrupted:
            if not self._dumped:
                self._writer.write(self.io, _dump(self.queue, self.ip, self.skip))
                self._dumped = True
            return
        # ``run`` never steps an empty program: its pass has no position.
        if not self.program:
            return
        queue = self.queue
        (self.ip, self.skip), push, popped = _advance(
            (self.ip, self.skip), self.program, queue[0] if queue else None
        )
        if popped:
            queue.popleft()
        if push is not None:
            queue.append(push)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the parsed source and allocate state per invocation."""
    source = require_text_source(source, options, "six_seven_tag")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Return completion after printing the state at a repeated pass boundary."""
    machine = _Machine(code, io)
    cycle = drive_periodic(
        machine, machine.commands_per_pass, policy=CAPABILITIES.completion
    )
    return CompletionReport(CAPABILITIES.completion, cycle)


def run(code: str, io: IO) -> None:
    """Print the state once a pass boundary repeats."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
