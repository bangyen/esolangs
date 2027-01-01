"""Interpreter for Minsky Swap.

Syntax and execution:
    Two unbounded registers and a swappable register pointer.  The Nth ``~``
    jumps to the Nth number on the jump line, 1-based ("line N", per the wiki).
    A source whose first non-blank line starts ``inc(``, ``swap(`` or
    ``decnz(`` is RMSN: one ``inc();``, ``swap();`` or ``decnz(N);`` a line,
    ``decnz(N);`` a ``~`` jumping to line N.

Input/output:
    At the end the whole state prints once, a line a register:
    ``Register 1: 0`` and ``Register 2: [1]``, the register under the
    register pointer in brackets.

Errors:
    ProgramError: ``~`` with no jump number; an RMSN line that is not one
    of its three commands.

Decisions:
    * "The code line is split into characters, each character being a command",
      but a character that is no command is ignored, not rejected.
    * Jump number ``0`` names no command: that ``~`` falls through.
      Generated programs use neither leniency (a clean-room reading
      rejected both, 2026-10-30).
    * ``decnz();`` jumps to line 1; the page always gives ``decnz(N);``.
    * A jump past the last command ends the run.  The jump line's numbers
      are its runs of ASCII digits; anything else separates them.
    * The wiki defines no I/O, so the final state is this package's output:
      the "two unbounded registers", named as the page's "first and second
      register", and the "register pointer", marked on the register under
      it.  The cursor has run off the end, so no command is marked.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from esolangs.languages.minsky_swap.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput, dump_text
from esolangs.runtime.memory import parse_integer
from esolangs.runtime.source_hints import syntax_error

_RMSN_START = re.compile(r"(?:inc|swap|decnz)\(")
_RMSN = re.compile(r"inc\(\);|swap\(\);|decnz\(([0-9]*)\);")
_NUMBERS = re.compile(r"[0-9]+")

#: One instant of a run: ``(ind, ptr, reg, dumped)`` -- the cursor, the
#: register pointer, both registers, and whether the end-of-run dump has
#: been printed.  A value, not a record: every transition below returns a
#: new one rather than editing one in place, and the registers are a tuple
#: for the same reason.
#:
#: ``dumped`` is state because the dump is a once-per-run effect that
#: happens *after* the cursor has run off the end, so the position alone
#: cannot tell "about to dump" from "already dumped".  Both semantic
#: captures include it.
#:
#: The program and its jump table are deliberately not in here.  Neither
#: changes during a run, so carrying them would put constant data in every
#: value the cycle detector stores.
type _State = tuple[int, int, tuple[int, int], bool]


# :func:`_advance` is a pure transition over an immutable ``_State`` with no ``io``
# argument; :class:`_Machine` is the mutable shell that rebinds one state per ``step()``
# and does the one dump on the halting step.
def _advance(state: _State, prog: str, targets: Mapping[int, int]) -> _State:
    """Return the state after executing one command.

    ``~`` decrements a nonzero register, else jumps to ``target - 2`` so the
    shared increment lands on ``target - 1``; ``*`` swaps the pointer.  The
    dump is the caller's; ``dumped`` records that it happened.
    """
    ind, ptr, reg, dumped = state
    op = prog[ind]
    if op == "+":
        reg = (reg[0] + 1, reg[1]) if ptr == 0 else (reg[0], reg[1] + 1)
    elif op == "~":
        if reg[ptr]:
            reg = (reg[0] - 1, reg[1]) if ptr == 0 else (reg[0], reg[1] - 1)
        elif target := targets[ind]:
            ind = target - 2
    else:
        ptr ^= 1
    return (ind + 1, ptr, reg, dumped)


def _dump(ptr: int, reg: tuple[int, int]) -> str:
    """Return both registers, the one under the register pointer bracketed."""
    return dump_text(
        *(
            f"Register {k + 1}: {f'[{value}]' if k == ptr else value}"
            for k, value in enumerate(reg)
        )
    )


def _parse(code: str) -> tuple[str, list[int]]:
    """Return the compact-notation program and its jump-line numbers."""
    prog = ""
    nums: list[int] = []

    lines = [line for raw in source_lines(code) if (line := raw.strip())]
    if lines and _RMSN_START.match(lines[0]):
        for line in lines:
            match = _RMSN.fullmatch(line)
            if match is None:
                raise syntax_error(
                    "RMSN requires one command per line",
                    "put one inc();, swap(); or decnz(N); command on each line",
                )
            if line[0] == "i":
                prog += "+"
            elif line[0] == "s":
                prog += "*"
            else:
                prog += "~"
                nums.append(parse_integer(match[1]) if match[1] else 1)
    else:
        first, *rest = source_lines(code) or [""]
        prog = re.sub("[^+~*]", "", first)
        if rest:
            nums = list(map(parse_integer, _NUMBERS.findall(rest[0])))

    return prog, nums


_WORKSPACE_MODEL = WorkspaceModel(
    "minsky-swap-v2", ("instruction", "selected", "registers", "dumped", "input_cursor")
)


_Image = tuple[str, Mapping[int, int]]


def _prepare_source(code: str) -> _Image:
    program, nums = _parse(code)

    # The Nth tilde jumps to the Nth number on the jump line; targets
    # are 1-based (so a jump to N runs the (N-1)th command).
    tildes = [i for i, ch in enumerate(program) if ch == "~"]
    if len(tildes) > len(nums):
        raise syntax_error(
            "unmatched '~' with no jump target",
            "supply one 1-based jump target on the second line for each ~",
        )
    return program, MappingProxyType(dict(zip(tildes, nums, strict=False)))


class _Machine:
    """Per-run Minsky Swap state: the program, both registers, and the cursor."""

    #: Whether the tape/registers are written on the step *after* the halt.
    #: It belongs to the language, not to whoever is stepping it: ``run``
    #: ends its loop with one more ``step()``, so a caller who stops at
    #: ``halted`` has driven the program correctly and still holds none of
    #: its output.
    completion = CAPABILITIES.completion

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Parse ``code`` and start both registers at zero."""
        self.io = io
        self.prog, self.targets = (
            _prepare_source(code) if isinstance(code, str) else code
        )

        # ``halted`` is read twice per command -- once by ``run``'s loop and
        # once by ``step``'s guard -- so the length is taken once here.
        self.size = len(self.prog)
        self.state: _State = (0, 0, (0, 0), False)
        self._writer = _BufferedOutput()

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def ind(self) -> int:
        return self.state[0]

    @property
    def ptr(self) -> int:
        return self.state[1]

    @property
    def reg(self) -> tuple[int, int]:
        """Both registers, first then second."""
        return self.state[2]

    @property
    def dumped(self) -> bool:
        """Whether the end-of-run register dump has already been printed."""
        return self.state[3]

    @property
    def halted(self) -> bool:
        """Whether the cursor has reached the end of the program."""
        return self.state[0] >= self.size

    # The VM's language-shaped view: Two registers + pointer; ip the cursor, memory
    # both registers.

    @property
    def ip(self) -> int:
        """The current instruction position."""
        return self.state[0]

    @property
    def memory(self) -> list[int]:
        """The addressable cells."""
        return list(self.state[2])

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=self.state[0],
            selected=self.state[1],
            registers=self.state[2],
            dumped=(
                self.state[3]
                if not accepted
                else WorkspaceVariant("pending_output", (accepted,))
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = self.state
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one command, dumping the registers once the cursor ends.

        The transition's ``dumped`` flag keeps it to one dump however often a
        halted machine is stepped.
        """
        ind, ptr, reg, dumped = self.state
        if ind >= self.size:
            if not dumped:
                text = _dump(ptr, reg)
                if isinstance(self.io, ScriptedIO):
                    self._writer.write(self.io, text)
                else:
                    self.io.print_str(text)
                self.state = (ind, ptr, reg, True)
            return
        self.state = _advance(self.state, self.prog, self.targets)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Parse source once and build fresh state for each run."""
    if not isinstance(source, str):
        raise TypeError("minsky_swap machines require text source")
    if options:
        raise TypeError("minsky_swap machines accept no runtime options")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Execute a Minsky Swap program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Execute a Minsky Swap program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
