"""Interpreter for bit~.

Syntax and execution:
    A bit pool with a pointer: ``~`` flips the current bit, ``>``/``<`` move
    the pointer, ``)`` reads a character and flips "the current bit and the
    next 7 bits ... according to the ASCII character code", ``(`` prints the
    character those eight bits hold, and ``{``/``}`` loop on the current bit.
    A loop that keeps extending the pool never repeats a state. Use
    ``ExecutionLimits(execution_timeout=...)`` to bound a run.

Errors:
    ProgramError: an unmatched bracket, when it would jump (the Ruby port looped).
    InputExhaustedError: ``)`` at EOF (the cross-check exits 3).

Decisions:
    * The pool starts as eight zero cells; ``>`` extends it with a zero cell
      when the eight-bit window would run past the end.
    * ``<`` at cell 0 prepends a zero cell: the page's "move ... to the
      left" names no left edge.
    * The window is read MSB first: the current bit is the code's high bit.
    * ``)`` XORs the character's code point mod 256 into the window (as
      Boolfuck: a byte, not U+0100), and reads newlines too.
    * ``(`` prints ``chr`` of the window, so 128-255 are Latin-1.
    * A bracket's partner is found only when the bracket jumps; an unmatched
      bracket that falls through runs on.
    * ``)`` at EOF raises.
    * Other characters are ignored.
"""

from __future__ import annotations

from collections.abc import Mapping
from functools import partial
from typing import Any

from esolangs.languages.bit_tilde.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.brackets import unmatched
from esolangs.runtime.io import IO, _BufferedOutput

type _State = tuple[int, int, tuple[int, ...]]
#: Cursor, pointer, cells to the left, active window, cells to the right.
type _Core = tuple[int, int, Stack[int], int, Stack[int]]


def _match(code: str, ind: int, step: int) -> int:
    """Return the index of the bracket matching ``code[ind]``.

    ``step`` 1 forward, -1 back; no match is ``ValueError``.
    """
    start = ind
    depth = step
    while depth:
        ind += step
        if not 0 <= ind < len(code):
            # The scan walks away from the bracket, so the position named
            # is the one it started from -- the bracket that has no match,
            # not wherever the walk fell off the code.
            raise unmatched(code[start], start)
        if code[ind] == "{":
            depth += 1
        elif code[ind] == "}":
            depth -= 1
    return ind


def _advance(state: _Core, char: str, byte: int | None, target: int | None) -> _Core:
    """Move the eight-bit window, saving the bit that leaves either edge."""
    ind, ptr, left, window, right = state
    if char == "~":
        window ^= 128
    elif char == ">":
        left = window >> 7, left
        incoming, right = right if right is not None else (0, None)
        window = ((window << 1) & 255) | incoming
        ptr += 1
    elif char == "<":
        right = window & 1, right
        if left is None:
            incoming = 0
        else:
            incoming, left = left
            ptr -= 1
        window = (incoming << 7) | (window >> 1)
    elif byte is not None:
        window ^= byte
    elif target is not None:
        ind = target
    return ind + 1, ptr, left, window, right


_WORKSPACE_MODEL = WorkspaceModel(
    "bit-tilde-v1", ("tape", "pointer", "instruction", "input_cursor")
)


class _Machine:
    """Per-run bit~ state: the bit pool, the pointer, and the cursor."""

    def __init__(self, code: str, io: IO) -> None:
        """Start with an eight-cell pool at the origin."""
        self.io = io
        self.code = code
        # ``halted`` is read twice per character -- once by ``run``'s loop
        # and once by ``step``'s guard -- so the length is taken once here.
        self.size = len(code)
        self._core: _Core = (0, 0, None, 0, None)
        self._writer = _BufferedOutput()

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return self._core[0], self._core[1], self.tape

    @state.setter
    def state(self, state: _State) -> None:
        ind, ptr, tape = state
        self._core = (
            ind,
            ptr,
            from_values(tape[:ptr]),
            int("".join(map(str, tape[ptr : ptr + 8])), 2),
            from_values(reversed(tape[ptr + 8 :])),
        )

    @property
    def ind(self) -> int:
        return self._core[0]

    @property
    def cell(self) -> int:
        return self._core[1]

    @property
    def tape(self) -> tuple[int, ...]:
        _, _, left, cell, right = self._core
        return (
            *values(left),
            *tuple((cell >> shift) & 1 for shift in range(7, -1, -1)),
            *reversed(values(right)),
        )

    @property
    def halted(self) -> bool:
        """Whether the cursor has reached the end of the code."""
        return self._core[0] >= self.size

    # The VM's language-shaped view: Bit pool + pointer; ip the cursor, memory the pool.

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.tape)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        instruction = self._core[0]
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            tape=self.tape,
            pointer=self._core[1],
            instruction=(
                WorkspaceVariant("pending_output", (instruction, accepted))
                if accepted
                else instruction
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        ind, cell, tape = self.state
        boundary = (tape, cell, ind, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one character, advancing the cursor.

        The shell does I/O and the bracket search, only when the bracket would jump.
        """
        state = self._core
        ind = state[0]
        if ind >= self.size:
            return
        char = self.code[ind]
        byte = target = None
        if char == ")":
            byte = self.io.input_char() % 256  # As Boolfuck: a byte, not U+0100.
        elif char == "(":
            output = chr(state[3])
            self._writer.write(
                self.io, output, first=partial(self.io.print_char, output)
            )
        elif char == "{" and not state[3] & 128:
            target = _match(self.code, ind, 1)
        elif char == "}" and state[3] & 128:
            target = _match(self.code, ind, -1)
        self._core = _advance(state, char, byte, target)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind source; each IO-bound construction owns fresh runtime state."""
    source = require_text_source(source, options, "bit_tilde")

    return RuntimePlan(partial(_Machine, source), partial(_execute, source))


def _execute(code: str, io: IO) -> CompletionReport:
    """Run a bit~ program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a bit~ program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
