r"""INTERCAL-72 with the C-INTERCAL extensions: a language built to be unlike any.

Syntax and execution:
    A program is a list of statements, run top to bottom.  Each opens with ``DO``
    or ``PLEASE`` (one fifth to one third must say ``PLEASE``, else E079 or
    E099), optionally after a ``(label)``, and may add ``NOT`` (start abstained)
    and ``%n`` (run with n% chance), and end ``ONCE`` or ``AGAIN``.

    - Values are 16-bit onespot ``.1`` and 32-bit twospot ``:1`` scalars, and
      tail ``,1`` and hybrid ``;1`` arrays, dimensioned ``,1 <- #3 BY #4`` and
      indexed ``,1 SUB #2 #1``.  Constants are ``#n``, 0-65535.
    - The operators are mingle ``$`` (interleave two 16-bit values' bits),
      select ``~`` (keep the left's bits where the right has ones, packed
      right), and unary ``&`` ``V`` ``?`` (and, or, xor of each bit with its
      neighbour, rotating).  Sparks ``'`` and rabbit-ears ``"`` group.
    - ``.1 <- expr`` assigns.  ``(n) NEXT`` calls label n, pushing a return;
      ``RESUME #k`` returns k levels up, ``FORGET #k`` drops k returns without
      going anywhere.  ``COME FROM (n)``
      takes control whenever label n finishes.  ``ABSTAIN FROM`` and
      ``REINSTATE`` switch statements off and on by label or by gerund
      (``CALCULATING``); ``STASH``/``RETRIEVE`` save and restore variables,
      ``IGNORE``/``REMEMBER`` make them read-only.  ``GIVE UP`` halts.
    - ``WRITE IN`` reads numbers spelt as digit words (``ONE TWO``); ``READ
      OUT`` prints them in Roman numerals.  An array reads and writes the
      Turing Tape: characters as differences, bits reversed.

    Also here: computed ``ABSTAIN``, ``COME FROM`` by expression and gerund,
    ``NEXT FROM`` and ``TRY AGAIN``.  Not implemented: the system library,
    threads, backtracking, ``CREATE``, operand overloading, ``PIN``, CLC-INTERCAL
    I/O and wimpmode.

    A ``%n`` draws at random; ``esolangs.run(..., seed=s)`` fixes the draw.

Input/output:
    Numeric ``WRITE IN`` at EOF raises; Turing Tape input stores 256 at EOF.

Errors:
    HaltError: every INTERCAL error, naming its E-number.  Unparsable
    statements are E000 syntax errors raised only when executed;
    program-wide checks (labels, politeness E079/E099, NEXT/ABSTAIN/COME
    FROM targets) raise at load.  No ProgramError arises.
    InputExhaustedError: numeric ``WRITE IN`` at EOF.

Decisions:
    * A statement starts at ``DO``/``PLEASE`` even inside a word
      (``DOUBLE``), as C-INTERCAL lexes; a label starts one only before an
      identifier.  A line with no identifier that is a complete core command
      stays its own statement.
    * Politeness keeps the stricter one-fifth to one-third rule for any
      length; running off the end halts quietly instead of E633.
    * ``READ OUT`` separates values by a newline and ends none with one: the
      manual prints "one value per line" and says nothing of a newline after
      the last, where C-INTERCAL ends each value's line.
    * Zero prints a lone overbar over an empty line, as the manual says; a
      value below 4000 prints one line, where C-INTERCAL prints an empty
      overbar line first.  From 4000 up a group's units of 3 or less are
      written as ``M`` in the group below, as C-INTERCAL does; the page says
      only "butchered Roman numerals".
    * Whitespace may split a number from its sigil and its own digits, as
      C-INTERCAL's lexer allows, though the manual says it cannot.
    * Digit words read in any case, split at any whitespace; C-INTERCAL wants
      upper case split at spaces.  Of two errors in one statement, the
      right-hand side's is raised before the target subscript's.
    * ``READ OUT`` takes any expression; a subscript list holds bare operands,
      and a subscripted element may be the left operand of a binary operator.
    * Array elements start at 0, where C-INTERCAL leaves them uninitialised;
      ``RETRIEVE`` restores an array even if it is undimensioned.
    * Turing Tape characters are code points; the tape differences are taken
      modulo 256 and output bytes are written as code points 0-255.  Input
      stores ``(c - last) % 256`` with no bit reversal (``ZER`` reads back
      as ``eÝu``); only output reverses bits.  Array I/O needs a
      one-dimensional array: a 2-D one is E241.
    * ``ONCE``/``AGAIN`` take effect when the statement is reached (for
      ``COME FROM`` when it fires); a computed ``COME FROM`` is checked at
      every labelled statement, a gerund one after every statement of that
      kind.
    * Select takes its right operand's width, as some compilers do by the
      page; its main rule (16 bits when fewer than 16 are selected) is not
      followed.
    * An ungrouped chain of binary operators (``#1 $ #2 ~ #3``) is an E000
      syntax error: "There is no operator precedence in INTERCAL; operators
      must be grouped" (the page).
    * A unary operator may also come before its operand (``V.1``).
    * Two ``COME FROM`` statements aimed at one label are E555 at load: one
      thread.
    * A ``COME FROM`` fires after its labelled statement even when that
      statement is abstained or loses its ``%`` draw.
    * ``ABSTAIN FROM`` a label abstains a ``GIVE UP`` too; the page never
      mentions ``GIVE UP``.
    * An IGNOREd onespot assigned more than 65535 still raises E275: the
      overflow is the assignment's error, not a write IGNORE drops.
"""

from __future__ import annotations

import gc
from collections.abc import Hashable, Mapping, Sequence
from dataclasses import dataclass, replace
from functools import partial
from typing import Any, NamedTuple

from esolangs.exceptions import EsolangError, HaltError
from esolangs.languages.intercal.interpreter._parse import (
    _fail,
    _Key,
    _load,
    _Node,
    _SelfAbstain,
    _Statement,
    _statements,
    _unary,
)
from esolangs.languages.intercal.interpreter._pmap import _PMap
from esolangs.languages.intercal.interpreter._semantics import (
    _advance,
    _link,
    _NeedDraw,
    _NeedInput,
    _Program,
    _snapshot,
    _State,
    _thaw,
)
from esolangs.languages.intercal.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._fault import _Fault
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._proof import BranchFailure, branch_outcomes
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.randomness import Randomness, draw

_WORKSPACE_MODEL = WorkspaceModel(
    "intercal-v2",
    (
        "instruction",
        "scalars",
        "arrays",
        "ignored",
        "stashes",
        "abstentions",
        "returns",
        "last_input",
        "last_output",
        "open_line",
        "input_cursor",
    ),
)


class _Image(NamedTuple):
    lines: tuple[str, ...]
    program: _Program
    abstained: tuple[int, ...]


class _StatementProgress(NamedTuple):
    draws: tuple[int, ...]
    inputs: tuple[int | str | None, ...]
    flushed: int | tuple[int, int]


def _prepare_source(code: str) -> _Image:
    lines = tuple(_statements(code))
    # The parse trees are acyclic, but the collector rescans the growing
    # heap: a 38,688-line n=22 load took 4.92 s, 4.17 s without it (3.14.7).
    collecting = gc.isenabled()
    gc.disable()
    try:
        statements = tuple(_load(line) for line in lines)
    finally:
        if collecting:
            gc.enable()
    polite = sum(statement.polite for statement in statements)
    if not lines or polite * 5 < len(lines) or polite * 3 > len(lines):
        raise _fail(
            "E079" if polite * 5 < len(lines) else "E099",
            "INTERCAL program is insufficiently or excessively polite",
            hint="use PLEASE on one fifth to one third of the statements",
        )
    program = _link(statements)
    abstained = tuple(int(statement.abstained) for statement in statements)
    return _Image(lines, program, abstained)


class _Machine:
    """Parsed INTERCAL statements and the immutable run state.

    ``step`` is the shell: it draws and reads only when the pure transition
    asks and writes what it returns.
    """

    def __init__(
        self, code: str | _Image, io: IO, rng: Randomness | None = None
    ) -> None:
        self.io = io
        self._writer = _BufferedOutput()
        self._rng = rng
        self._draws: list[int] = []
        self._inputs: list[int | str | None] = []
        self._flushed = 0
        image = _prepare_source(code) if isinstance(code, str) else code
        self.lines, self._program, abstained = image
        self.state = _State(
            0,
            _PMap(),
            _PMap(),
            frozenset(),
            _PMap(),
            abstained,
            (),
            0,
            0,
        )

    @property
    def halted(self) -> bool:
        return self.state.ind >= len(self._program.statements)

    @property
    def ip(self) -> int:
        return self.state.ind

    @property
    def memory(self) -> list[int]:
        return [value for _key, value in sorted(self.state.scalars.items())]

    @property
    def stack(self) -> list[object]:
        return [resume for resume, _origin in self.state.nexts]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        s = self.state
        progress = self._statement_progress()
        instruction: int | WorkspaceVariant = s.ind
        if progress is not None:
            instruction = WorkspaceVariant("pending_statement", (s.ind, *progress))

        def array(value: int | tuple[tuple[int, ...], _PMap[int, int]]) -> Hashable:
            if isinstance(value, int):
                return value
            dimensions, data = value
            return dimensions, frozenset(data.items())

        return _WORKSPACE_MODEL.capture(
            instruction=instruction,
            scalars=frozenset(s.scalars.items()),
            arrays=frozenset(
                (key, dimensions, frozenset(data.items()))
                for key, (dimensions, data) in s.arrays.items()
            ),
            ignored=s.ignored,
            stashes=frozenset(
                (key, tuple(array(value) for value in values))
                for key, values in s.stashes.items()
            ),
            abstentions=s.abstained,
            returns=s.nexts,
            last_input=s.last_in,
            last_output=s.last_out,
            open_line=s.open_line,
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[Any, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (*_snapshot(self.state), self.io.progress())
        progress = self._statement_progress()
        return (*boundary, progress) if progress is not None else boundary

    def _statement_progress(self) -> _StatementProgress | None:
        accepted = self._writer.accepted
        flushed = (self._flushed, accepted) if accepted else self._flushed
        if self._draws or self._inputs or flushed:
            return _StatementProgress(tuple(self._draws), tuple(self._inputs), flushed)
        return None

    def branching_snapshot(self) -> tuple[Any, ...]:
        """Return immutable state for exhaustive ``%`` branch search."""
        return self.snapshot()

    def branching_halted(self, state: Any) -> bool:
        """Report whether an immutable state has run past its last statement."""
        return bool(state[0] >= len(self._program.statements))

    def _restore(self, state: tuple[Any, ...]) -> _State:
        """Rebuild a run state from a snapshot tuple."""
        (
            ind,
            scalars,
            arrays,
            ignored,
            stashes,
            abstained,
            nexts,
            last_in,
            last_out,
            open_line,
        ) = state[:10]
        return _State(
            ind=ind,
            scalars=_PMap(dict(scalars)),
            arrays=_PMap(
                {
                    key: (dimensions, _PMap(dict(data)))
                    for key, dimensions, data in arrays
                }
            ),
            ignored=frozenset(ignored),
            stashes=_PMap(
                {
                    key: tuple(_thaw(value) for value in values)
                    for key, values in stashes
                }
            ),
            abstained=tuple(abstained),
            nexts=tuple(nexts),
            last_in=last_in,
            last_out=last_out,
            open_line=open_line,
        )

    def branching_successors(
        self, state: Any, limit: int
    ) -> tuple[tuple[Any, ...] | BranchFailure, ...] | None:
        """Enumerate statements, including paths that fault or request input.

        Replays the pure transition over explicit draw prefixes: a missing
        draw is filled with ``0`` (the scripted default) and every position
        the run drew at is also tried with ``99``, which forces the other
        outcome of a ``%chance`` qualifier.
        """
        current: tuple[Any, ...] = state
        if limit < 1:
            return None
        if self.branching_halted(current):
            return (current,)
        cursor = current[10]
        progress: _StatementProgress | None = current[11] if len(current) > 11 else None
        successors: list[tuple[Any, ...] | BranchFailure] = []
        pending = [progress.draws if progress is not None else ()]
        inputs = progress.inputs if progress is not None else ()
        branch = self._restore(current)
        while pending:
            prefix = pending.pop()
            base = len(prefix)
            draws = list(prefix)
            while True:
                try:
                    new_state, _effects, _used = _advance(
                        branch, self._program, draws, inputs
                    )
                except _NeedDraw:
                    # Each new draw needs the current path and one flipped prefix.
                    if len(successors) + len(pending) + len(draws) - base + 2 > limit:
                        return None
                    draws.append(0)
                    continue
                except _NeedInput:
                    successors.append(BranchFailure())
                except _Fault as fault:
                    if not isinstance(fault.error, EsolangError):
                        raise fault.error from None
                    successors.append(BranchFailure(fault.error))
                else:
                    successors.append((*_snapshot(new_state), cursor))
                break
            filled = tuple(draws)
            pending.extend((*filled[:at], 99) for at in range(base, len(filled)))
        return branch_outcomes(successors)

    def step(self) -> None:
        """Execute one statement, drawing and reading only as asked.

        The shell performs the draws and reads the pure transition asks for
        and writes what it returns.  Each request flushes the output computed
        before it. Keep accepted effects until the transition commits so a
        fault leaves the same statement resumable.
        """
        if self.halted:
            return
        while True:
            try:
                state, effects, _used = _advance(
                    self.state, self._program, self._draws, self._inputs
                )
            except _NeedDraw as need:
                self._flush_pending(need.effects)
                self._draws.append(draw(self._rng, 100))
                continue
            except _NeedInput as need:
                self._flush_pending(need.effects)
                if need.kind == "char":
                    try:
                        self._inputs.append(self.io.input_char())
                    except EOFError:
                        self._inputs.append(None)
                else:
                    self._inputs.append(self.io.input_str())
                continue
            except _Fault as fault:
                self._flush_pending(fault.effects)
                raise fault.error from None
            break
        self._flush_pending(effects)
        self.state = state
        self._draws.clear()
        self._inputs.clear()
        self._flushed = 0

    def _flush_pending(self, effects: Sequence[str]) -> None:
        """Count each accepted write to an uncommitted statement."""
        for text in effects[self._flushed :]:
            self._writer.write(self.io, text)
            self._flushed += 1


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain linked statements and bind independent invocation state."""
    if not isinstance(source, str):
        raise TypeError("intercal machines require text source")
    if options.keys() - {"rng"}:
        raise TypeError("intercal machines accept only the rng runtime option")
    image = _prepare_source(source)
    return RandomRuntimePlan.driven(
        partial(_Machine, image), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: str | _Image, io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Execute an INTERCAL program."""
    machine = _Machine(code, io, rng)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO, rng: Randomness | None = None) -> None:
    """Execute an INTERCAL program."""
    _execute(code, io, rng)
