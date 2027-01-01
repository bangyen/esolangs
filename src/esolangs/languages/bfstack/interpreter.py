"""Interpreter for BFStack.

Syntax and execution:
    Brainfuck commands on a stack: ``>`` pushes 0, ``<`` pops, ``+``/``-``
    adjust the top, ``.`` prints it, ``,`` pushes input, ``[`` skips past
    its ``]`` on a zero top and ``]`` jumps back on a nonzero one.

Input/output:
    ``,`` reads one Unicode character and ``.`` writes one.

Errors:
    ProgramError: an unmatched ``[`` when skipped (top zero).
    InputExhaustedError: ``,`` at EOF.
    HaltError: ``<``, ``+``, ``-``, ``.`` or ``[`` on an empty stack (pop or
    output); ``]`` with no open loop on an empty stack or a nonzero top.

Decisions:
    * ``+``/``-`` wrap mod 256 (the page gives no width); ``,`` pushes the
      character's code point unreduced ("ASCII input"), so a value above 255
      lasts until ``+`` or ``-`` reduces it.
    * A ``[`` needs no partner while entered, as in the original's forward
      scan (``>+[`` runs and halts); an unopened ``]`` on a zero top falls
      through, having nothing to jump to.
    * Characters other than the eight commands are comments and take no
      step: the cursor passes them with the command before.
    * The stack starts empty, so ``+`` first raises; the page gives no
      initial value.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from types import MappingProxyType
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.languages.bfstack.lifecycle import CAPABILITIES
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
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error


class _State(NamedTuple):
    """One instant of a run: the code cursor, the data stack, the loop stack.

    A value: every transition returns a new one, and both stacks are tuples.

    The loop stack is state, not scratch: ``]`` reads the position its ``[``
    pushed, so two runs on the same command with different loop stacks go
    different places next.

    The code is a transition parameter, not a field: it is constant, and
    carrying it would put it in every value the cycle detector stores.
    """

    ind: int
    stk: tuple[int, ...]
    lst: tuple[int, ...]


#: The commands that read the top of the data stack, and so cannot run on
#: an empty one.  ``>`` pushes and ``,`` pushes, so neither needs an
#: operand; ``]`` needs a *loop* stack entry, which is checked separately.
_NEEDS_OPERAND = frozenset("<+-.[")


def _forward_table(code: str) -> dict[int, int | None]:
    """Map every ``[`` to its ``]``, or to ``None`` when it has none.

    Built once at load: scanning per skip was 95% of the worst row at nine
    inputs (502 skips over 2,080 characters, x2.8 per input against x2.0).
    Unmatched brackets are run-time errors, so this never raises.
    """
    table: dict[int, int | None] = {}
    stack: list[int] = []
    for ind, char in enumerate(code):
        if char == "[":
            stack.append(ind)
            table[ind] = None
        elif char == "]" and stack:
            table[stack.pop()] = ind
    return table


def _advance(
    ind: int, char: str, top: int, opener: int | None, jumps: Mapping[int, int | None]
) -> int:
    """Return the next cursor after the shell validates operands and loop partners.

    An unopened ``]`` (``opener`` None) on a zero top falls through: it jumps
    only "if the top of the stack isn't 0".
    """
    if char == "]" and opener is not None:
        return opener
    if char == "[" and not top:
        target = jumps[ind]
        assert target is not None
        return target + 1
    return ind + 1


_WORKSPACE_MODEL = WorkspaceModel(
    "bfstack-v1", ("data_stack", "loop_stack", "instruction", "input_cursor")
)


#: The page's eight commands; every other character is a comment.
COMMANDS = "><+-.,[]"

#: Source, forward jumps, and the comment-skipping table (comments take no
#: step; ``None`` when the source has none).
type _Image = tuple[str, Mapping[int, int | None], tuple[int, ...] | None]


def _prepare_source(code: str) -> _Image:
    return (
        code,
        MappingProxyType(_forward_table(code)),
        next_commands(code, COMMANDS),
    )


class _Machine:
    """A BFStack run: two growable stacks with an immutable state view."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Start with an empty data stack and loop stack."""
        self.io = io
        self._writer = _BufferedOutput()
        self.code, self._jumps, self._skip = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        # ``halted`` is read twice per command -- once by ``run``'s loop and
        # once by ``step``'s guard -- so the length is taken once here.
        self.size = len(self.code)
        self._ind = 0 if self._skip is None else self._skip[0]
        self._data: list[int] = []
        self._loops: list[int] = []

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return _State(self._ind, tuple(self._data), tuple(self._loops))

    @state.setter
    def state(self, state: _State) -> None:
        self._ind = state.ind
        self._data = list(state.stk)
        self._loops = list(state.lst)

    @property
    def ind(self) -> int:
        return self._ind

    @property
    def stk(self) -> tuple[int, ...]:
        return tuple(self._data)

    @property
    def lst(self) -> tuple[int, ...]:
        return tuple(self._loops)

    @property
    def halted(self) -> bool:
        """Whether the cursor has reached the end of the code."""
        return self._ind >= self.size

    # The VM's language-shaped view.  BFStack's store *is* its data stack, so
    # ``stack`` carries it and ``memory`` is empty -- the loop stack is
    # control flow, not addressable state, and stays out of both.

    @property
    def ip(self) -> int:
        """The code cursor."""
        return self._ind

    @property
    def stack(self) -> list[int]:
        """The data stack, bottom first."""
        return self._data.copy()

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of cycle grouping."""
        instruction = self._ind
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            data_stack=self.stk,
            loop_stack=self.lst,
            instruction=(
                instruction
                if accepted is None
                else WorkspaceVariant("pending_output", (instruction, accepted))
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        ind, stk, lst = self.state
        boundary = (stk, lst, ind, self.io.progress())
        return self._writer.snapshot(boundary)

    def step(self) -> None:
        """Execute one command, advancing the cursor.

        The two I/O effects and all three error cases are here.
        """
        if self.halted:
            return
        ind, stk, lst = self._ind, self._data, self._loops
        char = self.code[ind]
        if char in _NEEDS_OPERAND and not stk:
            raise HaltError(
                f"{char!r} at position {ind} needs a value on the stack and "
                f"the stack is empty",
                hint="push a value before reading or removing the stack top",
            )
        if char == "]" and not lst and not (stk and not stk[-1]):
            raise HaltError(
                f"']' at position {ind} closes a loop that never opened",
                hint="add the matching loop opener before this closing instruction",
            )
        if char == "[" and not stk[-1] and self._jumps[ind] is None:
            # The original scanned the cursor to the end before it noticed
            # the bracket was unmatched, leaving the machine halted.  A
            # caller that catches the error still sees that, so the cursor
            # is moved here rather than left where the scan began.
            self._ind = self.size
            raise syntax_error("unmatched '['", "close the loop with ]")
        if char == ".":
            io = self.io
            out = chr(stk[-1])
            if isinstance(io, ScriptedIO):
                self._writer.write(io, out, first=partial(io.print_char, out))
            else:
                io.print_char(out)
        elif char == ",":
            stk.append(self.io.input_char())
        elif char == ">":
            stk.append(0)
        elif char == "<":
            stk.pop()
        elif char == "+":
            stk[-1] = (stk[-1] + 1) % 256
        elif char == "-":
            stk[-1] = (stk[-1] - 1) % 256
        elif char == "[" and stk[-1]:
            lst.append(ind)
        ind = _advance(
            ind,
            char,
            stk[-1] if stk else 0,
            lst.pop() if char == "]" and lst else None,
            self._jumps,
        )
        self._ind = ind if self._skip is None else self._skip[ind]


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the forward jumps and bind fresh stacks per run."""
    source = require_text_source(source, options, "bfstack")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a BFStack program, halting on an invalid empty-stack operation."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a BFStack program, halting on an invalid empty-stack operation."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
