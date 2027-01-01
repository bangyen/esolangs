r"""Interpreter for cheeseburger.

Dragoneater67's 2026 machine of two instructions, run top to bottom in an
implicit infinite loop over unbounded nonnegative cells.  Nothing jumps or
compares: a program chooses only which cell a copy goes through.

Syntax:
    One instruction a line: ``+n``, or ``~a b`` with either address
    possibly negative.

Commands:
    ``+n``    add 1 to cell n
    ``~a b``  ``**b = **a``: cells a and b hold the addresses to copy
              between.  A negative a reads a character into the cell that
              cell b names, a negative b prints the value of the cell that
              cell a names, mod 256, and two negatives halt.

Input/output:
    Characters in and out; a read at EOF raises.

Errors:
    ProgramError: a line that is neither instruction, or ``+`` of a
        negative address.
    InputExhaustedError: a read at EOF.

Decisions:
    * Every cell starts at 0.  The prose is silent; the page's XKCD Random
      Number example, whose task is to print 4, increments cell 0 52 times
      and prints the cell that cell 1 names, so cell 1 starts at 0 and cell
      0 does too.
    * A blank line is no instruction, and a program with none halts at once:
      its loop has no step to run.
    * A read at EOF raises: the page gives no EOF value.
    * A read stores the character's code point, non-ASCII included, though
      the page says "an ASCII character".
    * A print writes ``chr(value % 256)``, so 128 to 255 print as Latin-1.
    * The program splits on newlines, each line is stripped of surrounding
      whitespace, and spaces or tabs separate ``a`` from ``b``.
"""

import re
from collections.abc import Callable, Mapping
from typing import Any

from esolangs.languages.cheeseburger.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

_LINE = re.compile(r"\+([0-9]+)|~(-?[0-9]+)[ \t]+(-?[0-9]+)")
#: ``+n`` is ``(n, None)``; ``~a b`` is ``(a, b)``.
type _Instruction = tuple[int, int | None]


def _parse(code: str) -> list[_Instruction]:
    program: list[_Instruction] = []
    for line in source_lines(code):
        text = line.strip()
        if not text:
            continue
        found = _LINE.fullmatch(text)
        if found is None:
            raise syntax_error(
                f"{text!r} is not a cheeseburger instruction",
                "write +n or ~a b, one a line",
            )
        cell, source, target = found.groups()
        program.append((int(cell), None) if cell else (int(source), int(target)))
    return program


def _reads(instruction: _Instruction) -> bool:
    """Whether the instruction takes a character."""
    source, target = instruction
    return target is not None and source < 0 <= target


def _advance(
    instruction: _Instruction, read: Callable[[int], int], byte: int | None = None
) -> tuple[tuple[int, int] | None, str | None, bool]:
    """Return one instruction's cell write, its output, and whether it halts.

    Pure: a read arrives as ``byte`` and cells are read through ``read``.
    """
    source, target = instruction
    if target is None:
        return (source, read(source) + 1), None, False
    if source < 0:
        if target < 0:
            return None, None, True
        assert byte is not None
        return (read(target), byte), None, False
    value = read(read(source))
    if target < 0:
        return None, chr(value % 256), False
    return (read(target), value), None, False


_WORKSPACE_MODEL = WorkspaceModel(
    "cheeseburger-v1", ("cells", "instruction", "input_cursor")
)


class _Machine:
    """The cells that are not 0 and the place in the program."""

    def __init__(self, code: str | list[_Instruction], io: IO) -> None:
        self.io = io
        self.program = _parse(code) if isinstance(code, str) else code
        self.memory: dict[int, int] = {}
        self.ip = 0
        self._halted = not self.program
        self._writer = _BufferedOutput()
        self._input_retry = RejectedInput()

    @property
    def halted(self) -> bool:
        return self._halted

    def _read(self, address: int) -> int:
        return self.memory.get(address, 0)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            cells=frozenset(self.memory.items()),
            instruction=WorkspaceVariant("pending_output", (self.ip, accepted))
            if accepted
            else self.ip,
            input_cursor=self._input_retry.cursor(self.io.progress()),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the run state, hashable for cycle detection."""
        boundary = self._input_retry.snapshot(
            (self.ip, frozenset(self.memory.items()), self.io.progress())
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        if self._halted:
            return
        instruction = self.program[self.ip]
        byte = None
        if _reads(instruction):
            byte = self._input_retry.read(self.io, self.io.input_char)
        write, out, self._halted = _advance(instruction, self._read, byte)
        if out is not None:
            self._writer.write(self.io, out)
        if write is not None:
            address, value = write
            if value:
                self.memory[address] = value
            else:
                self.memory.pop(address, None)
        if not self._halted:
            self.ip = (self.ip + 1) % len(self.program)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse once; each invocation owns its runtime state."""
    if not isinstance(source, str):
        raise TypeError("cheeseburger machines require text source")
    if options:
        raise TypeError("cheeseburger machines accept no runtime options")
    program = _parse(source)

    def build(io: IO) -> _Machine:
        return _Machine(program, io)

    def execute(io: IO) -> CompletionReport:
        return drive(build(io), policy=CAPABILITIES.completion)

    return RuntimePlan(build, execute)


def _execute(code: str, io: IO) -> CompletionReport:
    """Run a cheeseburger program."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a cheeseburger program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
