"""Interpreter for OwO.

Syntax and execution:
    A 1D command stream (``>``, ``-``, ``!``, ``/``, ``.``, ``,``; other
    characters are ignored) executes left-to-right in an implicit infinite
    loop over a cyclic 7-cell tape of unbounded nonnegative integers
    initialized to zero, with the tape pointer starting at cell 0.

Commands:
    ``>`` moves the pointer right (mod 7) and increments the new cell.
    ``-`` decrements the current cell (clamped at 0).
    ``!`` halts execution.
    ``/`` jumps to immediately after the next ``/`` (wrapping around the
    loop) when the current cell is 0; otherwise advances by one command.
    ``.`` prints ``chr(cell % 256)``.
    ``,`` reads one ASCII character and stores its code in the current cell.

Input/output:
    ``,`` reads one character from stdin (raising ``InputExhaustedError`` at
    EOF); ``.`` writes one character (``cell % 256``) to stdout.

Errors:
    InputExhaustedError: ``,`` at EOF.

Decisions:
    * ``-`` on 0 clamps at 0: the page states "unbounded nonnegative integer
      cells" and names no error, and its own ``INCA`` decrements a 0 and
      counts three runs as 3 only with the clamp.  Generated programs rely on
      it.
    * An unpaired ``/`` wraps around the implicit infinite loop to after
      itself (i.e. advances by one). Generated programs pair every ``/``
      strictly forward.
    * A program with no commands halts: the loop has nothing to execute.
    * Non-command characters are ignored; generated programs emit only the
      six command characters.
    * The tape has the page's default 7 cells; its Turing-completeness
      section's 5 is not selectable.  ``,`` at EOF raises: the page gives no
      end value.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, NamedTuple

from esolangs.languages.owo.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput

TAPE_LENGTH = 7
_COMMANDS = frozenset(">-!/.,")

_WORKSPACE_MODEL = WorkspaceModel(
    "owo-v1",
    ("instruction", "pointer", "cells", "stopped", "input_cursor"),
)


class _Program(NamedTuple):
    ops: str
    positions: tuple[int, ...]
    next_slash: tuple[int, ...]


class _State(NamedTuple):
    pc: int
    pointer: int
    cells: tuple[int, ...]
    done: bool


def _compile(source: str) -> _Program:
    ops_list: list[str] = []
    positions: list[int] = []
    for index, ch in enumerate(source):
        if ch in _COMMANDS:
            ops_list.append(ch)
            positions.append(index)
    ops = "".join(ops_list)
    length = len(ops)
    next_slash = [0] * length
    slashes = [i for i, ch in enumerate(ops) if ch == "/"]
    if slashes:
        for idx, pos in enumerate(slashes):
            target = slashes[(idx + 1) % len(slashes)]
            next_slash[pos] = (target + 1) % length
    return _Program(ops, tuple(positions), tuple(next_slash))


def _advance(
    state: _State, program: _Program, byte: int | None = None
) -> tuple[_State, str | None]:
    """Return the state after one command and any output character.

    Pure: ``byte`` is what ``,`` read; output leaves as the return value.
    """
    pc, pointer, cells, done = state
    if done or not program.ops:
        return state, None
    op = program.ops[pc]
    length = len(program.ops)
    out: str | None = None
    if op == "!":
        return _State(pc, pointer, cells, done=True), None
    if op == ">":
        pointer = (pointer + 1) % len(cells)
        updated = list(cells)
        updated[pointer] += 1
        cells = tuple(updated)
        pc = (pc + 1) % length
    elif op == "-":
        if cells[pointer] > 0:
            updated = list(cells)
            updated[pointer] -= 1
            cells = tuple(updated)
        pc = (pc + 1) % length
    elif op == "/":
        pc = program.next_slash[pc] if cells[pointer] == 0 else (pc + 1) % length
    elif op == ".":
        out = chr(cells[pointer] % 256)
        pc = (pc + 1) % length
    elif op == ",":
        assert byte is not None
        updated = list(cells)
        updated[pointer] = byte
        cells = tuple(updated)
        pc = (pc + 1) % length
    return _State(pc, pointer, cells, done=False), out


class _Machine:
    """OwO execution machine over a compiled command stream."""

    def __init__(self, source: str | _Program, io: IO) -> None:
        self.program = _compile(source) if isinstance(source, str) else source
        self.io = io
        self._state = _State(0, 0, (0,) * TAPE_LENGTH, done=False)
        self._writer = _BufferedOutput()

    @property
    def halted(self) -> bool:
        return (self._state.done or not self.program.ops) and not self._writer.accepted

    @property
    def ind(self) -> int:
        if self._state.done or not self.program.positions:
            return 0
        return self.program.positions[self._state.pc]

    @property
    def pointer(self) -> int:
        return self._state.pointer

    @property
    def cells(self) -> tuple[int, ...]:
        return self._state.cells

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and storage."""
        accepted = self._writer.accepted
        pc, pointer, cells, done = self._state
        return _WORKSPACE_MODEL.capture(
            instruction=pc,
            pointer=pointer,
            cells=cells,
            stopped=WorkspaceVariant("pending_output", (done, accepted))
            if accepted
            else done,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        return self._writer.snapshot((*self._state, self.io.progress()))

    def step(self) -> None:
        if self.halted:
            return
        if self._writer.accepted:
            self._writer.write(self.io, "")
            return
        if not self.program.ops:
            return
        op = self.program.ops[self._state.pc]
        byte = self.io.input_char() if op == "," else None
        self._state, out = _advance(self._state, self.program, byte)
        if out is not None:
            self._writer.write(self.io, out)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind text source; each IO port receives fresh machine state."""
    text = require_text_source(source, options, language="OwO")
    compiled = _compile(text)

    def build(io: IO) -> _Machine:
        return _Machine(compiled, io)

    return RuntimePlan.driven(build, policy=CAPABILITIES.completion)


def _execute(source: str | _Program, io: IO) -> CompletionReport:
    return drive(_Machine(source, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run ``code`` to completion on ``io``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
