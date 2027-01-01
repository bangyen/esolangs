"""Interpreter for Trill Gag.

Dragoneater67's queue language (wiki rev. 208658), derived from the Core BIX
Queue Subset ``a vf fd``.

Syntax:
    ``queue | program``: whitespace-separated nonnegative decimal integers,
    the queue's starting items front first, one ``|``, then the program.

Execution:
    The pointer starts at the program's first value.  A step reads the queue's
    front: if it is nonzero it is decremented, the value under the pointer is
    appended, and the pointer moves 2; a zero is deleted and the pointer moves
    1.  The pointer wraps at the end.

Input/output:
    No I/O and no halt.  A lap ends when the pointer wraps; the run stops at
    the first lap boundary that repeats an earlier one (Brent's rule) and
    prints the queue on one line, ``Queue: 1 0 0 0 0 0 6``: front first, space
    separated; then the instruction pointer, ``Pointer: 0``.

Errors:
    ProgramError: no ``|`` or more than one, a word that is not a decimal
    integer, an empty program; at run time an empty queue, or a 2-step move
    from the last value (raised as ValueError).

Decisions:
    * The page gives the program and queue as sequences and no syntax: the
      queue is written first, behind a ``|``.
    * The page has no I/O and no halt: the result is the queue at a repeated
      lap boundary, on a ``Queue:`` line (the page's "the queue").  The
      program never changes, so it is not printed.  The instruction pointer
      is at its first value at every lap boundary; it still prints, as
      ``Pointer:`` (67tag's label), since the dump is the whole state.  Generated
      programs settle on one-lap cycles, so the print does not depend on
      where Brent's rule meets them.
    * A step from an empty queue is unstated and raises; so is a 2-step move
      from the last value, which wraps to the first value or the second
      depending on how "wraps around" counts.  Generated programs reach
      neither: their pointer leaves the last value by 1 step, or by 2 from
      the one before it, landing on the first under either reading.
    * The page has no example program.
    * An empty program is refused when parsed, as the page gives it no
      meaning; an empty queue parses and raises on its first step.
"""

from collections import deque
from collections.abc import Mapping
from typing import Any, NamedTuple

from esolangs.exceptions import ProgramError
from esolangs.languages.trill_gag.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.source_hints import syntax_error

_HINT = "write the queue, a |, then the program; for example 1 | 1"


class _Image(NamedTuple):
    queue: tuple[int, ...]
    program: tuple[int, ...]


def _words(text: str) -> tuple[int, ...]:
    for word in text.split():
        if not (word.isascii() and word.isdigit()):
            raise syntax_error(f"{word!r} is not a decimal integer", _HINT)
    return tuple(int(word) for word in text.split())


def _parse(code: str) -> _Image:
    parts = code.split("|")
    if len(parts) != 2:
        raise syntax_error("Trill Gag takes exactly one | after the queue", _HINT)
    image = _Image(_words(parts[0]), _words(parts[1]))
    if not image.program:
        raise syntax_error("the program is empty", _HINT)
    return image


def _advance(ip: int, front: int | None, size: int) -> tuple[int, bool]:
    """Return the next pointer and whether the step appends (else it deletes).

    Pure: the queue's front arrives as ``front`` (``None`` on an empty queue).
    """
    if front is None:
        raise ProgramError("a step from an empty queue (unstated by the page)")
    if not front:
        return (ip + 1) % size, False
    if ip == size - 1:
        raise ProgramError(
            "a 2-step move from the last value (where it wraps is unstated)"
        )
    return (ip + 2) % size, True


_WORKSPACE_MODEL = WorkspaceModel("trill-gag-v1", ("queue", "pointer"))


class _Machine:
    """One run: the queue and the pointer, with Brent's rule over laps."""

    def __init__(self, code: str | _Image, io: IO | None = None) -> None:
        self.io = io if io is not None else IO()
        self._writer = _BufferedOutput()
        image = code if isinstance(code, _Image) else _parse(code)
        self.program = image.program
        self.queue: deque[int] = deque(image.queue)
        self.ip = 0
        self.halted = False
        #: Brent's rule over lap boundaries: the anchor, laps since it, and
        #: the power of two at which it moves.
        self._anchor: tuple[int, ...] = tuple(self.queue)
        self._laps = 0
        self._power = 1

    @property
    def memory(self) -> list[int]:
        """The queue, front first."""
        return list(self.queue)

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete state, hashable."""
        return self._writer.snapshot((tuple(self.queue), self.ip, self.halted))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the queue and the pointer."""
        return WorkspaceSnapshot(_WORKSPACE_MODEL, (tuple(self.queue), self.ip))

    def step(self) -> None:
        """Run one step; at a repeated lap boundary, print the queue and halt."""
        if self.halted:
            return
        queue = self.queue
        front = queue[0] if queue else None
        ip, appends = _advance(self.ip, front, len(self.program))
        if appends:
            queue[0] -= 1
            queue.append(self.program[self.ip])
        else:
            queue.popleft()
        wrapped = ip < self.ip
        self.ip = ip
        if wrapped:
            self._lap()

    def _lap(self) -> None:
        # The pointer can wrap only onto the first value (a 2-step move from
        # the last raises), so every lap boundary has ip 0 and the queue alone
        # is the state.
        state = tuple(self.queue)
        if state == self._anchor:
            queue = " ".join(["Queue:", *map(str, state)])
            self._writer.write(self.io, dump_text(queue, f"Pointer: {self.ip}"))
            self.halted = True
            return
        self._laps += 1
        if self._laps == self._power:
            self._anchor = state
            self._laps = 0
            self._power *= 2


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; each run gets a fresh machine."""
    source = require_text_source(source, options, "trill_gag")
    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Step to the first repeated lap boundary, which prints the queue."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run ``code`` until a lap boundary repeats, then print the queue."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
