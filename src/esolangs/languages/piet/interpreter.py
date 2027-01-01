"""Interpreter for Piet: the program is a picture, and colour changes are the commands.

Spec: https://www.dangermouse.net/esoteric/piet.html.

Syntax:
    An image is a grid
    of codels in 18 colours (six hues, three lightnesses) plus white and black.
    Same-coloured neighbours form a block.

    Entering a new coloured block runs a command chosen by how far the hue and
    lightness stepped, cyclically, from the old block to the new one.
    ``push`` pushes the size of the block left; ``pointer`` turns dp clockwise
    by the popped value and ``switch`` flips cc that many times; ``roll`` pops
    a depth and a count and rotates that many of the values beneath.

    push: hue +0, lightness +1
    pop: hue +0, lightness +2
    add: hue +1, lightness +0
    subtract: hue +1, lightness +1
    multiply: hue +1, lightness +2
    divide: hue +2, lightness +0
    mod: hue +2, lightness +1
    not: hue +2, lightness +2
    greater: hue +3, lightness +0
    pointer: hue +3, lightness +1
    switch: hue +3, lightness +2
    duplicate: hue +4, lightness +0
    roll: hue +4, lightness +1
    in(number): hue +4, lightness +2
    in(char): hue +5, lightness +0
    out(number): hue +5, lightness +1
    out(char): hue +5, lightness +2

Execution:
    Execution starts in the top-left
    block and leaves it along the direction pointer (dp: right, down, left,
    up), picking the far edge's left or right corner by the codel chooser (cc).
    Blocked by black or the image edge, it flips cc, then turns dp, and halts
    after eight failed tries.  White is crossed in a straight slide and runs
    nothing.  A colour outside the 18 standard ones is treated as white.

Input/output:
    Input commands share a cursor: character reads preserve newlines;
    numeric reads consume whitespace-delimited integers.  Input commands at
    EOF are ignored.

Decisions:
    * A command that cannot be performed (too few values, division by zero,
      a negative or too-deep roll) leaves the stack untouched; npiet pops a
      failed roll's two values.
    * A roll of depth 0 is not a failure: it pops both and moves nothing.
    * An output char outside Unicode is popped and not printed.
    * Division floors, as the spec's mod does (npiet truncates).
    * A numeric read consumes a token that is not an integer and ignores it;
      npiet's scanf leaves it unread.
    * A white slide that revisits a codel and direction halts, the
      dangermouse rule; the page names only the black-block stop.
    * A colour outside the 18 is white, and input at EOF is ignored; the
      page fixes neither.
    * A black top-left codel halts at once with no output; the page starts
      execution there and says nothing of a black start.
"""

from __future__ import annotations

import operator
import re
from collections.abc import Callable, Mapping
from functools import cache
from typing import Any

from esolangs.languages.piet._geometry import Image as _Image
from esolangs.languages.piet._geometry import Move
from esolangs.languages.piet._geometry import colour as _colour
from esolangs.languages.piet.lifecycle import CAPABILITIES
from esolangs.raster import Raster
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import raster_script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.codels import BLACK
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer

__all__ = ["run"]

Point = tuple[int, int]


_INTEGER = re.compile(r"[+-]?[0-9]+")


#: ``(current, dp, cc, stack, halted)``: the codel the pointer is in, the
#: direction pointer (0 right, clockwise), the codel chooser (-1 left,
#: 1 right), the stack, and whether the run has ended.  A plain tuple:
#: a NamedTuple's constructor cost 11% of the step rate.
type _State = tuple[Point, int, int, tuple[int, ...], bool]


_WINDOW = 16


type _Effect = tuple[str, int] | None

#: The commands that pop two values and push one, ``second op top``.
_BINARY: dict[tuple[int, int], Callable[[int, int], int]] = {
    (1, 0): operator.add,
    (1, 1): operator.sub,
    (1, 2): operator.mul,
    (2, 0): operator.floordiv,
    (2, 1): operator.mod,
    (3, 0): lambda second, top: int(second > top),
}
_DIVISIONS = {(2, 0), (2, 1)}


def _binary(change: tuple[int, int], stack: tuple[int, ...]) -> tuple[int, ...]:
    """Apply a two-value command; too few values or a zero divisor do nothing."""
    if len(stack) < 2 or (change in _DIVISIONS and stack[-1] == 0):
        return stack
    return (*stack[:-2], _BINARY[change](stack[-2], stack[-1]))


def _roll(stack: tuple[int, ...]) -> tuple[int, ...]:
    """Pop a depth and a count; rotate that deep a slice that many times.

    A negative depth, or one past the stack, does nothing.  Depth 0 is a
    valid roll of nothing: both values still pop.
    """
    if len(stack) < 2:
        return stack
    depth, rolls = stack[-2:]
    if not 0 <= depth <= len(stack) - 2:
        return stack
    stack = stack[:-2]
    rolls = rolls % depth if depth else 0
    if not rolls:
        return stack
    return (*stack[:-depth], *stack[-rolls:], *stack[-depth:-rolls])


def _command(
    change: tuple[int, int], size: int, stack: tuple[int, ...]
) -> tuple[tuple[int, ...], int, int, _Effect]:
    """Run the command a ``(hue, lightness)`` change names.

    Return the new stack, the dp turn, the cc flips, and any I/O for the
    shell to perform.  A command that cannot run leaves the stack as it is.
    """
    turn = flips = 0
    effect: _Effect = None
    match change:
        case (0, 1):  # push
            stack = (*stack, size)
        case (0, 2):  # pop
            stack = stack[:-1]
        case (2, 2) if stack:  # not
            stack = (*stack[:-1], int(stack[-1] == 0))
        case (3, 1) if stack:  # pointer
            stack, turn = stack[:-1], stack[-1]
        case (3, 2) if stack:  # switch
            stack, flips = stack[:-1], stack[-1]
        case (4, 0) if stack:  # duplicate
            stack = (*stack, stack[-1])
        case (4, 1):  # roll
            stack = _roll(stack)
        case (4, 2):  # in(number)
            effect = ("read_num", 0)
        case (5, 0):  # in(char)
            effect = ("read_char", 0)
        case (5, 1) | (5, 2) if stack:  # out(number), out(char)
            kind = "write_num" if change == (5, 1) else "write_char"
            stack, effect = stack[:-1], (kind, stack[-1])
        case _ if change in _BINARY:
            stack = _binary(change, stack)
    return stack, turn, flips, effect


def _advance(state: _State, move: Move) -> tuple[_State, _Effect]:
    """Apply one resolved movement and its colour command to private run state."""
    current, _, _, stack, halted = state
    if halted:
        return state, None
    target, dp, cc, size, change = move
    if target is None:
        return (current, dp, cc, stack, True), None
    if change is None:
        return (target, dp, cc, stack, False), None
    stack, turn, flips, effect = _command(change, size, stack)
    cc = -cc if flips % 2 else cc
    return (target, (dp + turn) % 4, cc, stack, False), effect


_WORKSPACE_MODEL = WorkspaceModel(
    "piet-v1",
    (
        "position",
        "direction",
        "chooser",
        "stack",
        "input_cursor",
        "stopped",
        "input_reads",
    ),
)


def _prepare_raster(program: Raster, scale: int | None) -> _Image:
    return _Image(program._normalized(scale))  # noqa: SLF001


class _Machine:
    """A Piet run: one immutable state rebound after each pure transition."""

    ip_shape = "grid"
    #: An input command at EOF is ignored and the run goes on, so an
    #: underfed program answers another row (``10000000`` fed ``01``: 1).
    eof_is_a_value = True

    @staticmethod
    def perform_io(
        stack: tuple[int, ...],
        effect: _Effect,
        io: IO,
        read_succeeded: Callable[[], None] | None = None,
        writer: _BufferedOutput | None = None,
    ) -> tuple[int, ...]:
        """Perform a transition's I/O and return the resulting immutable stack."""
        if effect is None:
            return stack
        action, value = effect
        if action == "read_num":
            try:
                line = io.input_token()
            except EOFError:
                pass
            else:
                if read_succeeded is not None:
                    read_succeeded()
                # Not ``int``: it takes ``1_0`` and non-ASCII digits.
                if _INTEGER.fullmatch(line):
                    return (*stack, parse_integer(line))
        elif action == "read_char":
            try:
                value = io.input_char()
            except EOFError:
                pass
            else:
                if read_succeeded is not None:
                    read_succeeded()
                return (*stack, value)
        elif action == "write_num":
            if writer is not None and isinstance(io, ScriptedIO):
                writer.write(
                    io, format_integer(value), first=lambda: io.print_num(value)
                )
            else:
                io.print_num(value)
        elif 0 <= value <= 0x10FFFF and not 0xD800 <= value <= 0xDFFF:
            char = chr(value)
            if writer is not None and isinstance(io, ScriptedIO):
                writer.write(io, char, first=lambda: io.print_char(char))
            else:
                io.print_char(char)
        return stack

    def __init__(
        self, program: Raster | _Image, io: IO, *, scale: int | None = None
    ) -> None:
        self.image = (
            _prepare_raster(program, scale) if isinstance(program, Raster) else program
        )
        self.io = io
        self._input_reads = 0
        self._writer = _BufferedOutput()
        black = _colour(self.image.rows[0][0]) == BLACK
        self._prefix: list[int] = []
        self._core: _State = ((0, 0), 0, -1, (), black)

    @property
    def state(self) -> _State:
        current, dp, cc, _, halted = self._core
        return current, dp, cc, self.stack, halted

    @state.setter
    def state(self, state: _State) -> None:
        current, dp, cc, stack, halted = state
        self._prefix = list(stack[:-_WINDOW])
        self._core = current, dp, cc, stack[-_WINDOW:], halted

    @property
    def current(self) -> Point:
        return self._core[0]

    @property
    def dp(self) -> int:
        return self._core[1]

    @property
    def cc(self) -> int:
        return self._core[2]

    @property
    def stack(self) -> tuple[int, ...]:
        return (*self._prefix, *self._core[3]) if self._prefix else self._core[3]

    @property
    def halted(self) -> bool:
        return self._core[4]

    @property
    def ip(self) -> tuple[int, ...] | None:
        return (
            None
            if self.halted
            else (self.current[1], self.current[0], self.dp, self.cc)
        )

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            position=(
                WorkspaceVariant("pending_output", (*self.current, accepted))
                if accepted
                else self.current
            ),
            direction=self.dp,
            chooser=self.cc,
            stack=self.stack,
            input_cursor=self.io.progress(),
            stopped=self.halted,
            input_reads=self._input_reads,
        )

    def snapshot(self) -> tuple[object, ...]:
        boundary = (
            self.current,
            self.dp,
            self.cc,
            self.stack,
            self.io.progress(),
            self.halted,
            self.image.key,
            self._input_reads,
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def _read_succeeded(self) -> None:
        self._input_reads += 1

    def step(self) -> None:
        current, dp, cc, stack, halted = self._core
        if halted:
            return
        move = self.image.move(current, dp, cc)
        # Only roll can reach below the top two operands.
        if self._prefix:
            needed = 2
            if move[4] == (4, 1) and len(stack) + len(self._prefix) >= 2:
                depth = stack[-2] if len(stack) >= 2 else self._prefix[len(stack) - 2]
                if 0 <= depth <= len(stack) + len(self._prefix) - 2:
                    needed += depth
            if len(stack) < needed:
                take = max(_WINDOW, needed - len(stack))
                stack = (*self._prefix[-take:], *stack)
                del self._prefix[-take:]
                self._core = current, dp, cc, stack, halted
        state, effect = _advance(self._core, move)
        current, dp, cc, stack, halted = state
        stack = self.perform_io(
            stack, effect, self.io, self._read_succeeded, self._writer
        )
        if len(stack) > 2 * _WINDOW:
            self._prefix.extend(stack[:-_WINDOW])
            stack = stack[-_WINDOW:]
        self._core = current, dp, cc, stack, halted


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind fresh run state over normalized raster rows and requested scale."""
    if not isinstance(source, Raster):
        raise TypeError("piet machines require raster source")
    if options.keys() - {"scale"}:
        raise TypeError("piet machines accept only the scale runtime option")
    scale = options.get("scale")

    @cache
    def image() -> _Image:
        return _prepare_raster(source, scale)

    return RuntimePlan(
        lambda io: _Machine(image(), io), lambda io: _execute(image(), io)
    )


def _execute(
    program: Raster | _Image, io: IO, *, scale: int | None = None
) -> CompletionReport:
    """Execute a Piet image, detecting its codel scale."""
    machine = _Machine(program, io, scale=scale)
    return drive(machine, policy=CAPABILITIES.completion)


def run(program: Raster, io: IO, *, scale: int | None = None) -> None:
    """Execute a Piet image, detecting its codel scale."""
    _execute(program, io, scale=scale)


if __name__ == "__main__":
    raster_script_main("Piet", run)
