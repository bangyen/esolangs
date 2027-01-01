"""Interpreter for Bitdeque.

Syntax and execution:
    PUSH/INJECT append the register to the deque, POP/EJECT pop it (0 when
    empty), INVERT flips the register, GOTO N jumps to the Nth command,
    counting from 1 as "the Nth operation" reads, when it is nonzero.
    Running past the last command ends the program, as the page states
    ("thus causing the program to end").

Input/output:
    No input.  When the program ends the whole state is printed, a line
    each: the deque, left to right, space-separated, then the register:
    ``Deque: 1 0`` and ``Register: 0``.

Errors:
    ProgramError: a word that is not one of the six upper-case commands.
    HaltError: a taken ``GOTO 0``.

Decisions:
    * A target past the last command ends the run and a taken GOTO 0 raises
      HaltError (the wiki leaves both open).  Generated programs take neither:
      they halt by running off the last command.
    * The wiki has no I/O, so the state is printed at the end -- the repo's
      convention -- under the page's names, "a deque of bits and a
      register": ``Deque:`` (``Deque:`` alone when empty), then
      ``Register:``.  The instruction cursor is not printed: a run ends
      with it past the last command.
    * Commands are case-sensitive: only the upper-case spellings the page
      uses are commands, and any other word is refused.
    * ``GOTO``'s operand is the next whitespace-separated word, unsigned
      decimal digits (leading zeros allowed); ``GOTO4`` or ``GOTO +4`` is
      refused.
    * The ``[H] 100 1000:`` prefixes in the page's Hello, world! are
      annotations, not code; a program that keeps them is refused.
    * Labels (``X:``, ``GOTO name``) are refused: the page's Turing machine
      section uses them "for simplicity", but ``GOTO`` takes "a number".
"""

from __future__ import annotations

import re
from collections import deque
from collections.abc import Mapping
from typing import Any, NamedTuple

from esolangs.exceptions import HaltError
from esolangs.languages.bitdeque.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.memory import parse_integer
from esolangs.runtime.source_hints import keyword_hint, syntax_error


class _State(NamedTuple):
    """Immutable register, deque and post-halt dump state."""

    ind: int  # token cursor
    reg: int
    deq: tuple[int, ...]
    rendered: bool  # the end-of-run dump has been printed


_COMMANDS = ("INJECT", "PUSH", "EJECT", "POP", "INVERT", "GOTO")
_TOKEN = re.compile(r"(?<!\S)(INJECT|PUSH|EJECT|POP|INVERT|GOTO\s+\d+)(?!\S)")


def _advance(ind: int, reg: int, sym: str, popped: int) -> tuple[int, int]:
    """Resolve the register and instruction cursor using the popped bit."""
    if sym in ("POP", "EJECT"):
        reg = popped
    elif sym == "INVERT":
        reg ^= 1
    elif sym.startswith("GOTO") and reg:
        if not (target := parse_integer(sym[4:])):
            raise HaltError(
                "GOTO 0 names no command; commands count from 1",
                hint="GOTO 1 jumps to the first command",
            )
        ind = target - 2
    return ind + 1, reg


def _reject_stray_text(code: str) -> None:
    """Refuse a word that is not one of the six commands.

    A seventh word is never deliberate, and ``findall`` would skip it.
    """
    if stray := _TOKEN.sub(" ", code).split():
        raise syntax_error(
            f"{stray[0]!r} is not a Bitdeque command; the commands are "
            f"INJECT, PUSH, EJECT, POP, INVERT and GOTO n, in upper case",
            keyword_hint(
                stray[0],
                _COMMANDS,
                "write uppercase commands; GOTO takes a nonnegative target",
            ),
        )


_WORKSPACE_MODEL = WorkspaceModel(
    "bitdeque-v2", ("instruction", "register", "deque", "rendered", "input_cursor")
)


type _Image = tuple[str, ...]


def _prepare_source(code: str) -> _Image:
    _reject_stray_text(code)
    return tuple(_TOKEN.findall(code))


class _Machine:
    """Per-run Bitdeque state: the token cursor, register, and deque."""

    #: Whether the deque is printed on the step *after* the halt.
    #: It belongs to the language, not to whoever is stepping it: ``run``
    #: ends its loop with one more ``step()``, so a caller who stops at
    #: ``halted`` has driven the program correctly and still holds none of
    #: its output.
    completion = CAPABILITIES.completion

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Tokenize ``code`` and reset the register, deque, and cursor."""
        self.io = io
        self._writer = _BufferedOutput()
        self.tokens = _prepare_source(code) if isinstance(code, str) else code
        # ``halted`` is read twice per token -- once by ``run``'s loop and
        # once by ``step``'s guard -- so the length is taken once here.
        self.size = len(self.tokens)
        self._deque: deque[int] = deque()
        self._ind = self._reg = 0
        self._rendered = False

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return _State(self._ind, self._reg, tuple(self._deque), self._rendered)

    @state.setter
    def state(self, state: _State) -> None:
        self._ind, self._reg, values, self._rendered = state
        self._deque = deque(values)

    @property
    def ind(self) -> int:
        return self._ind

    @property
    def reg(self) -> int:
        return self._reg

    @property
    def deq(self) -> tuple[int, ...]:
        return tuple(self._deque)

    @property
    def rendered(self) -> bool:
        """Whether the end-of-run deque dump has already been printed."""
        return self._rendered

    @property
    def halted(self) -> bool:
        """Whether the cursor has passed the last token."""
        return self._ind >= self.size

    # The VM's language-shaped view: the deque is the store, and the one
    # register reads as a stack of one.

    @property
    def memory(self) -> list[int]:
        """The deque, front first."""
        return list(self._deque)

    @property
    def stack(self) -> list[object]:
        """The single register, as a one-element stack."""
        return [self._reg]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=self._ind,
            register=self._reg,
            deque=self.deq,
            rendered=(
                WorkspaceVariant("pending_output", (self._rendered, accepted))
                if accepted
                else self._rendered
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # The fields this returned before ``rendered`` joined the state, in
        # the same order.  ``rendered`` stays out: the detector compares
        # states of a running machine.
        ind, reg, deq, _rendered = self.state
        boundary = (self.tokens, ind, reg, deq, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Execute one token, printing the deque once the cursor ends.

        The print is the post-halt step, as other dumps spell it.
        """
        if self._ind >= self.size:
            if not self._rendered:
                self.render()
                self._rendered = True
            return
        sym = self.tokens[self._ind]
        values = self._deque
        if sym == "PUSH":
            values.append(self._reg)
        elif sym == "INJECT":
            values.appendleft(self._reg)
        popped = 0
        if values and sym == "POP":
            popped = values.pop()
        elif values and sym == "EJECT":
            popped = values.popleft()
        self._ind, self._reg = _advance(self._ind, self._reg, sym, popped)

    def render(self) -> None:
        """Print the deque, one value per space, then the register."""
        cells = "".join(f" {bit}" for bit in self._deque)
        self._writer.write(
            self.io, dump_text(f"Deque:{cells}", f"Register: {self._reg}")
        )


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain parsed source and give each invocation fresh state."""
    source = require_text_source(source, options, "bitdeque")
    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a Bitdeque program and print the deque at the end."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a Bitdeque program and print the deque at the end."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
