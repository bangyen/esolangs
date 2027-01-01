r"""Interpreter for Unsquare.

Syntax and execution:
    A stack with an accumulator: ``O``/``I`` push 0/1, ``A`` pops into the
    accumulator, ``S`` swaps the top two, ``+``/``-``/``x`` add 2, subtract
    2, double, ``P`` pushes it, ``o`` prints the top, ``i`` pushes the
    next input digit's value, ``>``/``<`` loop unless the accumulator is
    0 or 1.

Input/output:
    ``i`` reads the next character: an ASCII digit pushes its value (``0``
    pushes 0), any other character its Unicode code, whitespace included.
    ``i`` at EOF raises.

Errors:
    InputExhaustedError: ``i`` at EOF.
    HaltError: an empty pop; a swap or ``o`` without enough elements; an
        unmatched ``<`` or a ``>`` with no ``<`` (the cross-check exits 3).

Decisions:
    * ``o`` outputs "the top of the stack", so the wiki's Hello, world
      (``OA++...o``, an empty stack at every ``o``) errors here; its ``+``
      counts miss under any reading (printing the accumulator spells
      "Heffi, world").  The Talk page's corrected Hello, world runs as
      stated; its truth machine (``ioA`` then 24 ``-``) reads character
      codes, against the page's own, so it does not.
    * ``i`` "Wait[s] for user input, then push[es] it"; the page's own truth
      machine ``ioAx>Io<`` decides the reading: it halts on 0 and loops on 1
      only when ``i`` pushes the digit's value (under character codes it
      prints ``0`` then U+0001 forever).  So a digit pushes its value, one
      digit a read.  A non-digit pushes its character code (an edge case no
      example reaches), which keeps the page's cat ``iA>PoiA<`` copying text
      up to a ``0``/``1`` digit or EOF.
    * ``o`` prints the top's low 32 bits as a character when they are a code
      point (so -2**32 prints NUL), else the value in decimal.
    * ``i`` at EOF raises rather than pushing 0, so the page's cat ends on
      an EOF error.
    * The accumulator starts at 0; other characters are comments and take
      no step; a bracket without a partner halts even where no jump would be
      taken.
    * Output is characters by code point, so the cat prints a digit 2-9 as
      U+0002-U+0009 (``Hi 29!`` gives ``Hi \x02\t!``) and the truth machine
      prints U+0000 or U+0001, not ``0`` or ``1``.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.unsquare.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer

#: The largest value ``o`` can print as a character, and the surrogate range
#: it must not hand to ``chr``.  Anything else prints as a decimal instead.
_MAX_CHAR = 0x10FFFF
_SURROGATES = range(0xD800, 0xE000)

#: How many stack elements each command needs to run.  ``S`` is the only
#: one that needs two; the other two need one.  A command absent from
#: this mapping needs none.
_NEEDS = {"A": 1, "o": 1, "S": 2}

#: One instant of a run: ``(ind, acc, stack, jumps)`` -- the code cursor,
#: the accumulator, the data stack, and the jump-return stack.  A value, not
#: a record: every transition below returns a new one rather than editing
#: one in place, and both stacks are tuples for the same reason.
#:
#: The jump stack is state, not a scratch register: a ``<`` reads the
#: position a matching ``>`` pushed, so two runs sitting on the same command
#: with different jump stacks will go different places next.
#:
#: The code is deliberately not in here.  It does not change during a run,
#: so carrying it would put constant data in every value the cycle detector
#: stores.  It is a parameter to the transition instead.
type _State = tuple[int, int, tuple[int, ...], tuple[int, ...]]
type _Core = tuple[int, int, Stack[int], tuple[int, ...]]


def _partners(code: str) -> dict[int, int | None]:
    """Map openers to their closer, retaining lazy unmatched errors."""
    pairs: dict[int, int | None] = {}
    opens: list[int] = []
    for at, char in enumerate(code):
        if char == ">":
            opens.append(at)
            pairs[at] = None
        elif char == "<" and opens:
            pairs[opens.pop()] = at
    return pairs


# :func:`_advance` is pure and total over an immutable ``_Core``: ``_NEEDS`` lets the
# shell reject an underflow first and :func:`_partners` retains ``None`` for an
# unmatched ``>``.
def _advance(
    state: _Core,
    code: str,
    byte: int | None = None,
    target: int | None = None,
    skip: tuple[int, ...] | None = None,
) -> _Core:
    """Return the state after executing the command at the cursor.

    ``>`` records ``ind - 1`` so the shared increment leaves the jump stack
    one before the bracket, and ``<`` lands back on it.  ``skip`` is the
    source's comment-skipping table: a comment takes no step.
    """
    ind, acc, stack, jumps = state
    char = code[ind]
    if char == "O":
        stack = (0, stack)
    elif char == "I":
        stack = (1, stack)
    elif char == "A":
        assert stack is not None
        acc, stack = stack
    elif char == "S":
        assert stack is not None
        top, lower = stack
        assert lower is not None
        second, rest = lower
        stack = second, (top, rest)
    elif char == "+":
        acc += 2
    elif char == "-":
        acc -= 2
    elif char == "x":
        acc *= 2
    elif char == "P":
        stack = (acc, stack)
    elif char == "i":
        stack = (byte if byte is not None else 0, stack)
    elif char == ">":
        # The accumulator decides: 0 or 1 skips the loop, anything else
        # enters it and records where to come back to.
        if acc in (0, 1):
            ind = target if target is not None else ind
        else:
            jumps = (*jumps, ind - 1)
    elif char == "<":
        opening, jumps = jumps[-1], jumps[:-1]
        if acc not in (0, 1):
            ind = opening
    ind += 1
    return (ind if skip is None else skip[ind], acc, stack, jumps)


_WORKSPACE_MODEL = WorkspaceModel(
    "unsquare-v1",
    ("instruction", "accumulator", "stack", "jumps", "input_cursor", "input_reads"),
)


#: The page's commands; every other character is a comment.
COMMANDS = "OIAS+-xPoi><"

#: Source, loop partners, and the comment-skipping table (``None`` when the
#: source has no comment).
type _SourceImage = tuple[str, Mapping[int, int | None], tuple[int, ...] | None]


def _prepare_source(code: str) -> _SourceImage:
    return code, MappingProxyType(_partners(code)), next_commands(code, COMMANDS)


class _Machine:
    """Per-run Unsquare state: the stack, jump stack, accumulator, cursor."""

    def __init__(self, code: str | _SourceImage, io: IO) -> None:
        """Start with empty stacks, a zero accumulator, at the first token."""
        self.io = io
        self._writer = _BufferedOutput()
        self.code, self._partners, self._skip = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        # ``halted`` is read twice per command -- once by ``run``'s loop and
        # once by ``step``'s guard -- so the length is taken once here.
        self.size = len(self.code)
        start = 0 if self._skip is None else self._skip[0]
        self._core: _Core = (start, 0, None, ())
        self._input_reads = 0

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        ind, acc, stack, jumps = self._core
        return ind, acc, values(stack), jumps

    @state.setter
    def state(self, state: _State) -> None:
        ind, acc, stack, jumps = state
        self._core = ind, acc, from_values(stack), jumps

    @property
    def ind(self) -> int:
        return self._core[0]

    @property
    def acc(self) -> int:
        return self._core[1]

    @property
    def stack(self) -> tuple[int, ...]:
        """The data stack, bottom first."""
        return values(self._core[2])

    @property
    def jumps(self) -> tuple[int, ...]:
        return self._core[3]

    def load(self, stack: tuple[int, ...]) -> None:
        """Put ``stack`` under the machine without running anything.

        For watching what a short op-string does to a stack with depth.
        """
        ind, acc, _stack, jumps = self._core
        self._core = (ind, acc, from_values(stack), jumps)

    @property
    def halted(self) -> bool:
        """Whether the cursor has reached the end of the program."""
        return self._core[0] >= self.size

    # The VM's language-shaped view: accumulator + loop stack.  ``stack``
    # above already is the view.

    @property
    def ip(self) -> int:
        """The code cursor."""
        return self._core[0]

    @property
    def memory(self) -> list[int]:
        """The accumulator, the only cell this language addresses."""
        return [self._core[1]]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        instruction: int | WorkspaceVariant = self._core[0]
        accepted = self._writer.accepted
        if accepted:
            instruction = WorkspaceVariant("pending_output", (instruction, accepted))
        return _WORKSPACE_MODEL.capture(
            instruction=instruction,
            accumulator=self._core[1],
            stack=self.stack,
            jumps=self._core[3],
            input_cursor=self.io.progress(),
            input_reads=self._input_reads,
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # Both stacks are already tuples, so they go in as they stand, in
        # the order this returned before the fields moved into a state.
        ind, acc, stack, jumps = self.state
        boundary = (
            ind,
            acc,
            stack,
            jumps,
            self.io.progress(),
            self.code,
            self._input_reads,
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one command, advancing the cursor.

        I/O and all five error cases are here.  An unmatched ``>`` leaves the
        cursor at the end, so a caller catching the error sees a halted machine.
        """
        if self.halted:
            return
        ind, acc, stack, jumps = self._core
        char = self.code[ind]
        need = _NEEDS.get(char, 0)
        if need and (stack is None or (need == 2 and stack[1] is None)):
            raise HaltError(
                "empty stack" if need == 1 else "swap needs two elements",
                hint=f"push {need} values before {char!r}",
            )
        if char == "<" and not jumps:
            raise HaltError(
                "unmatched <",
                hint="pair each loop or group opener with its corresponding closer",
            )
        target = None
        byte = None
        if char == ">":
            target = self._partners[ind]
            if target is None:
                self._core = (self.size, acc, stack, jumps)
                raise HaltError(
                    "unmatched >",
                    hint="pair each loop or group opener with its corresponding closer",
                )
        elif char == "o":
            assert stack is not None
            value = stack[0]
            codepoint = value & 0xFFFFFFFF
            if codepoint <= _MAX_CHAR and codepoint not in _SURROGATES:
                output = chr(codepoint)
                self._writer.write(
                    self.io, output, first=partial(self.io.print_char, output)
                )
            else:
                self._writer.write(
                    self.io,
                    format_integer(value),
                    first=partial(self.io.print_num, value),
                )
        elif char == "i":
            byte = _read_value(self.io.input_char())
            self._input_reads += 1
        self._core = _advance(self._core, self.code, byte, target, self._skip)


def _read_value(code: int) -> int:
    """Return what ``i`` pushes for ``code``: a digit's value, else the code."""
    return code - 48 if 48 <= code <= 57 else code


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain source and jump targets with fresh invocation state."""
    source = require_text_source(source, options, "unsquare")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _SourceImage, io: IO) -> CompletionReport:
    """Run an Unsquare program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run an Unsquare program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
