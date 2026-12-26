"""Interpreter for Collatz Multiverse.

Syntax and execution:
    Every line is ``[var1] = [var2] x + [var3], [DO|NOT] PRINT.``: an odd or
    zero var1 becomes ``var1 * var2 + var3``, an even one is halved, and
    ``DO`` prints a character. Variables start at 0.  ``arr[var]`` indexes
    an array (bare ``arr`` is ``arr[0]``); ``negativeOne`` starts at -1.
    ``input`` reads a whitespace-delimited integer (the spec defines no
    delimiters) and cannot be a target; ``lineNumber`` is the 1-based
    current line; assigning it sets the pointer, which then advances (the
    Collatz rule applies to it too).  Non-blank lines are numbered from 1.
    var2/var3 and indices must be names (the wiki rejects
    ``var = 3 x + 1``).

Errors:
    ProgramError: A malformed line, numeric literal or ``input`` redefined.
    InputExhaustedError: ``input`` at EOF.
    ArgumentError: An ``input`` token that is not an integer.

Decisions:
    * "input || Takes input, and uses that as a variable": an integer token,
      not a byte, and every ``input`` a line names is read, even on the even
      branch that ignores var2 and var3.
    * The published example maps 110 to ``A``. For other values the page
      leaves the mapping open; the interpreter uses the low byte.
    * "changing it moves it to that line number, but doesn't execute it": the
      pointer moves to N and then advances as usual, so line N is skipped and
      N = 0 resumes at line 1; only this reading gives "doesn't execute it"
      meaning.  Blank lines are not numbered.
    * ``Bx+`` splits at its last ``x``; the page allows ``x`` inside names
      (``k1x`` is one), so generated lines space it as ``B x+`` (a
      clean-room reading rejected every unspaced line, 2026-10-30).
    * A name may not start with a digit ("only letters, numbers, and
      underscore" is read as an identifier), so ``1a`` is a malformed line.
    * ``DO`` prints from var1's new value, the one the line assigns.
    * The run halts when the pointer is outside lines 1 to N: past the last
      line, or moved there by a ``lineNumber`` write.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import partial
from typing import Any, cast

from esolangs.languages.collatz_multiverse.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.source_hints import syntax_error

#: The registers, as an immutable name->value mapping.
type _Regs = tuple[tuple[str, int], ...]

#: The arrays, as an immutable name->(index->value) mapping.
type _Arrays = tuple[tuple[str, tuple[tuple[int, int], ...]], ...]

#: Canonical debugger view, ordered by register name, array name and index.
type _State = tuple[int, _Regs, _Arrays]


_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_LINE = re.compile(
    rf"^\s*({_NAME})(?:\[({_NAME})\])?\s*=\s*"
    rf"({_NAME})(?:\[({_NAME})\])?\s*x\s*\+\s*"
    rf"({_NAME})(?:\[({_NAME})\])?\s*,\s*(DO|NOT)\s+PRINT\.\s*$"
)


_WORKSPACE_MODEL = WorkspaceModel(
    "collatz-multiverse-v1", ("registers", "arrays", "instruction", "input_cursor")
)


def _prepare_source(code: str) -> tuple[_Line, ...]:
    parsed: list[_Line] = []
    for ln in code.splitlines():
        if not ln.strip():
            continue
        m = _LINE.fullmatch(ln)
        if not m:
            raise syntax_error(
                f"malformed line: {ln!r}",
                (
                    "write each line as name = coefficient x + constant, DO "
                    "PRINT. or NOT PRINT."
                ),
            )
        # Redefining ``input`` is malformed, and malformedness is a
        # property of the program text -- so it is rejected here with
        # the other two malformed cases rather than when the line
        # happens to run.  Checking it in ``step()`` made an
        # unreachable ``input =`` line (one a ``lineNumber`` jump skips)
        # legal, and made acceptance depend on stdin, since a jump
        # target can be read from input.
        if m.group(1) == "input":
            raise syntax_error(
                "input cannot be redefined",
                "assign to a writable register; input is read-only",
            )
        parsed.append(cast("_Line", m.groups()))
    return tuple(parsed)


class _Machine:
    """Per-run Collatz Multiverse state: registers, arrays, and the pointer."""

    def __init__(self, code: str | tuple[_Line, ...], io: IO) -> None:
        """Parse ``code`` into lines and start at line 1."""
        self.io = io
        self._writer = _BufferedOutput()
        self.parsed = _prepare_source(code) if isinstance(code, str) else code
        self.n = len(self.parsed)
        # ``negativeOne`` starts at -1; every other name starts at 0.
        self._ip = 1
        self._regs = {"negativeOne": -1}
        self._arrays: dict[str, dict[int, int]] = {}
        self._line_inputs: list[int] = []
        self._rejected_input = RejectedInput()

    @property
    def state(self) -> _State:
        arrays = tuple(
            (name, tuple(sorted(cells.items())))
            for name, cells in sorted(self._arrays.items())
        )
        return self._ip, tuple(sorted(self._regs.items())), arrays

    @state.setter
    def state(self, state: _State) -> None:
        self._ip, regs, arrays = state
        self._regs = dict(regs)
        self._arrays = {name: dict(cells) for name, cells in arrays}

    @property
    def ip(self) -> int:
        """The current line, 1-indexed."""
        return self._ip

    @property
    def registers(self) -> dict[str, int]:
        """The named registers."""
        return dict(sorted(self._regs.items()))

    @property
    def arrays(self) -> dict[str, dict[int, int]]:
        """The arrays, by name."""
        return {
            name: dict(sorted(cells.items()))
            for name, cells in sorted(self._arrays.items())
        }

    @property
    def halted(self) -> bool:
        """Whether the pointer has left the program."""
        return not (1 <= self._ip <= self.n)

    # The VM's language-shaped view: Named registers + line pointer; ip the line,
    # memory the regs.

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return [self._regs[name] for name in sorted(self._regs)]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        ip: int | WorkspaceVariant = self._ip
        pending = self._pending_input()
        if pending is not None:
            ip = WorkspaceVariant("pending_input", (ip, *pending))
        if accepted := self._writer.accepted:
            ip = WorkspaceVariant("pending_output", (ip, accepted))
        return _WORKSPACE_MODEL.capture(
            registers=frozenset(self._regs.items()),
            arrays=self._array_snapshot(),
            instruction=ip,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        state = (
            frozenset(self._regs.items()),
            self._array_snapshot(),
            self._ip,
            self.io.progress(),
        )
        pending = self._pending_input()
        boundary = state if pending is None else (*state, pending)
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def _array_snapshot(self) -> frozenset[tuple[str, frozenset[tuple[int, int]]]]:
        return frozenset(
            (name, frozenset(cells.items())) for name, cells in self._arrays.items()
        )

    def _pending_input(self) -> tuple[tuple[int, ...], str | None] | None:
        fault = self._rejected_input.details
        if self._line_inputs or fault is not None:
            return tuple(self._line_inputs), None if fault is None else fault[1]
        return None

    def step(self) -> None:
        """Execute one line, moving the pointer."""
        if self.halted:
            return
        line = self.parsed[self._ip - 1]
        value, index, next_ip = _advance(
            self._ip, self._regs, self._arrays, line, self._collect_reads(line)
        )
        if line[-1] == "DO":
            char = "A" if value == 110 else chr(value & 0xFF)
            self._writer.write(self.io, char, first=partial(self.io.print_char, char))
        name = line[0]
        if name != "lineNumber":
            if index:
                self._arrays.setdefault(name, {})[index] = value
            else:
                self._regs[name] = value
        self._ip = next_ip
        self._line_inputs.clear()

    def _collect_reads(self, line: _Line) -> tuple[int, ...]:
        """Read the remaining operands, retaining accepted input until commit."""
        while len(self._line_inputs) < line.count("input"):
            self._line_inputs.append(
                self._rejected_input.read(self.io, self.io.input_num)
            )
        return tuple(self._line_inputs)


#: One operand as parsed: a name, and the index name when it is an array
#: subscript.  Both halves are plain identifiers -- the language rejects
#: numeric literals -- so an index is always another variable to look up.
type _Operand = tuple[str, str | None]

#: One parsed line: the three operand name/index pairs and the print flag,
#: in the order the regex captures them.
type _Line = tuple[str, str | None, str, str | None, str, str | None, str]

#: An operand's value and its resolved array index, as read by ``_operand``.
type _Resolved = tuple[int, int]


def _operand(
    ip: int,
    regs: dict[str, int],
    arrays: dict[str, dict[int, int]],
    spec: _Operand,
    pending: list[int],
) -> _Resolved:
    """Read one operand's value and its resolved array index.

    ``pending`` (from ``_collect_reads``) is consumed front to back: an
    operand's index ``input`` before the operand's own ``input``.
    """
    name, index = spec
    idx = 0
    if index == "input":
        idx = pending.pop(0)
    elif index is not None:
        idx = ip if index == "lineNumber" else regs.get(index, 0)
    if name == "input":
        return pending.pop(0), idx
    if name == "lineNumber":
        return ip, idx
    # Cell zero shares the bare register, including negativeOne's initial value.
    if index is not None and idx != 0:
        cells = arrays.get(name)
        return (0 if cells is None else cells.get(idx, 0)), idx
    return regs.get(name, 0), idx


def _advance(
    ip: int,
    regs: dict[str, int],
    arrays: dict[str, dict[int, int]],
    line: _Line,
    reads: tuple[int, ...],
) -> tuple[int, int, int]:
    """Compute the value, target index and next line before output commits."""
    var1, idx1, var2, idx2, var3, idx3, _do_print = line
    pending = list(reads)

    current, target_index = _operand(ip, regs, arrays, (var1, idx1), pending)
    a, _ = _operand(ip, regs, arrays, (var2, idx2), pending)
    b, _ = _operand(ip, regs, arrays, (var3, idx3), pending)
    value = current * a + b if current == 0 or current % 2 != 0 else current // 2

    return value, target_index, value + 1 if var1 == "lineNumber" else ip + 1


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    source = require_text_source(source, options, "collatz_multiverse")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | tuple[_Line, ...], io: IO) -> CompletionReport:
    """Run a Collatz Multiverse program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Collatz Multiverse program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
