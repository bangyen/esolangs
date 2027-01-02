"""Cyclic tag interpreter.

Syntax and execution:
    Source is ``p0;p1;...;pk,queue``: bit-string productions, a comma, then the
    initial bit queue.  Whitespace is ignored and productions may be empty.  Each
    step deletes the queue's first bit and, if it was 1, appends the current
    production; either way the next production comes up.  The queue running dry
    halts the machine.

Input/output:
    No stdin is read and nothing is printed: a run halts or it repeats a state
    (the pointer and the queue), so generated programs answer by termination.

Errors:
    ProgramError: Not exactly one comma, a character outside ``01;,``, or a
        semicolon in the queue.

Decisions:
    * The page defines only the machine: the source notation and the silent
      halt are this package's.  The page has no output, and the last deleted
      bit is history, not state (the queue is empty at every halt), so a
      generated program answers 0 by halting and 1 by repeating a state.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from typing import Any

from esolangs.languages.cyclic_tag.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO
from esolangs.runtime.source_hints import syntax_error

type _Image = tuple[tuple[str, ...], str, tuple[int, ...]]


def _parse(code: str) -> _Image:
    """Return the productions, the queue, and each production's source offset."""
    positions = [at for at, c in enumerate(code) if not c.isspace()]
    source = "".join(code[at] for at in positions)
    if source.count(",") != 1 or not set(source) <= set("01;,"):
        raise syntax_error(
            "Cyclic tag requires productions,queue using bits and semicolons",
            (
                "write semicolon-separated bit productions, then a comma "
                "and bit queue; for example 1;0,1"
            ),
        )
    rules, queue = source.split(",")
    if ";" in queue:
        raise syntax_error(
            "Cyclic tag queue contains a semicolon",
            "put semicolons only before the comma; the queue is a bit string",
        )
    # A production starts the source or follows a semicolon, and the comma
    # always comes later, so an empty production still has a character.
    starts = [0, *(i + 1 for i, c in enumerate(source) if c == ";")]
    return tuple(rules.split(";")), queue, tuple(positions[i] for i in starts)


def _advance(read: int, program: tuple[str, ...], bit: str) -> tuple[int, str]:
    """Delete the front bit; a 1 returns the production to append."""
    return read + 1, program[read % len(program)] if bit == "1" else ""


_WORKSPACE_MODEL = WorkspaceModel(
    "cyclic-tag-v2", ("head", "live_bits", "input_cursor")
)


class _Machine:
    """The live bit queue and the deletion count."""

    completion = CAPABILITIES.completion

    def __init__(self, code: str | _Image, io: IO) -> None:
        self.io = io
        self.program, queue, self._starts = (
            _parse(code) if isinstance(code, str) else code
        )
        self.data = deque(queue)
        self.read = 0

    @property
    def halted(self) -> bool:
        return not self.data

    @property
    def head(self) -> int:
        """The index of the production the next step uses."""
        return self.read % len(self.program)

    @property
    def live(self) -> str:
        return "".join(self.data)

    @property
    def ip(self) -> int:
        return self._starts[self.head]

    @property
    def memory(self) -> list[int]:
        return [int(c) for c in self.live]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        return _WORKSPACE_MODEL.capture(
            head=self.head, live_bits=self.live, input_cursor=self.io.progress()
        )

    def snapshot(self) -> tuple[object, ...]:
        # Deleted bits cannot affect a later step.
        return (self.head, self.live, self.io.progress())

    def step(self) -> None:
        if not self.halted:
            # The append is an effect so the growing queue is never copied.
            bit = self.data.popleft()
            self.read, append = _advance(self.read, self.program, bit)
            self.data.extend(append)


def decided_steps(code: str) -> int:
    """Return the steps the termination decider takes to settle the answer.

    The count ``_halt_or_cycle_result`` reports for this program: the steps to
    halt, or those to the state it finds repeated, Brent's method over every
    step (checkpoints after steps 1, 3, 7, ...), which ``evaluate`` settles a
    row by.  Stepping costs a snapshot a step (plain_audit stepped 422 M times,
    723 s a job); here each step deletes one bit, so after step ``t`` the state
    is ``(t mod R, bits[t:end])``, a run of 0s only shortens the queue and is
    jumped whole, and the cost is per 1 and per checkpoint.
    """
    program, queue, _ = _parse(code)
    rules = [rule.encode() for rule in program]
    count = len(rules)
    data = bytearray(queue.encode())
    # Absolute bit positions: data[0] is bit ``base``; ``end`` bits were queued.
    base, end = 0, len(data)
    if not end:
        return 0
    # The tortoise: the state after step ``mark``; the next checkpoint ``due``.
    mark, kept, due = 0, bytes(data), 1

    def same(t: int) -> bool:
        return (
            (t - mark) % count == 0
            and end - t == len(kept)
            and data[t - base : end - base] == kept
        )

    now = 0
    while True:
        found = data.find(b"1", now - base)
        one = end if found < 0 else found + base
        # Steps now+1 .. one delete 0s; after step t the queue holds end - t bits.
        while now < one:
            last = min(one, due)
            if now < (t := end - len(kept)) <= last and t < end and same(t):
                return t
            if last == end:
                return end
            if last == due:
                mark, kept, due = due, bytes(data[due - base : end - base]), 2 * due + 1
            now = last
        # Step one + 1 deletes the 1 and appends its production.
        data += rules[one % count]
        end += len(rules[one % count])
        now = one + 1
        if now == end:
            return now
        if same(now):
            return now
        if now == due:
            mark, kept, due = now, bytes(data[now - base : end - base]), 2 * now + 1
        if now - base > 1 << 20 and 2 * (now - base) > len(data):
            del data[: now - base]
            base = now


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind fresh source-step machines; Cyclic tag has no runtime options."""
    source = require_text_source(source, options, "Cyclic tag")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Return completion once the queue runs dry."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run until the queue empties; nothing is printed."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
