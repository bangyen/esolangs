"""Interpreter for FRACTRAN.

Syntax and execution:
    John Conway's 1987 language: a program is an ordered list of positive
    fractions and a starting value.  A step multiplies the value by the first
    fraction that leaves an integer, and the run ends when none does.  The
    value is the whole machine -- no registers, instruction pointer or I/O --
    so data lives in the exponents of its prime factorization.

    The source is whitespace- or comma-separated tokens: the first is the
    starting value, the rest are the fractions in priority order.  Any may be
    written as a product of prime powers (``2^3*5`` is 40), notation only,
    which lets a generated program spell a value with thousands of digits
    without spelling the digits.  With no output vocabulary, the final
    value *is* the result, and this interpreter prints it. Small-base sources
    retain exact prime exponents and indexed guards; other sources use the literal
    integer scan. Debug values are materialized on request.

    No operation is invalid once a program parses (every step is a
    multiplication already checked to divide), so no HaltError arises and a value
    no fraction divides is the normal end.

Input/output:
    Nothing is read, so no EOF: a program's inputs are in its starting value.

Errors:
    ProgramError: An empty source, a token that is not a fraction or a product
    of powers, a zero or negative value, and a zero denominator.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, cast

from esolangs.languages.fractran.interpreter.index import (
    _POWER,
    TOKEN,
    Cursor,
    Factors,
    FactorWrites,
    Index,
    advance,
    compile_index,
    factor_writes,
    integer,
)
from esolangs.languages.fractran.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer
from esolangs.runtime.source_hints import syntax_error

#: A fraction, as the numerator and denominator it was written with.
type _Fraction = tuple[int, int]
#: The whole run as a value: the current number, and whether the value the
#: run stopped on has been printed.  The fractions are fixed for the run, so
#: they are not part of the state.
type _State = tuple[int, bool]

#: Cursor only when rules <= this many per prime of the start: beyond it the
#: n=10 shipped control paid 296 secondary updates vs 14 scan probes.
_RULES_PER_PRIME = 16


def _product(text: str) -> int:
    """Return the value of a product of powers such as ``2^3*5``."""
    total = 1
    for factor in text.split("*"):
        found = _POWER.match(factor)
        if found is None:
            raise syntax_error(
                f"{factor!r} is not a FRACTRAN number or power",
                ("write a decimal integer or a power such as 2^3; join factors with *"),
            )
        base, exponent = found.group(1), found.group(2)
        total *= int(base) ** (1 if exponent is None else int(exponent))
    return total


def _parse(code: str) -> tuple[int, tuple[_Fraction, ...], tuple[int, ...]]:
    """Return the starting value, the fractions, and each token's offset."""
    tokens = [(found.start(), found.group()) for found in TOKEN.finditer(code)]
    if not tokens:
        raise syntax_error(
            "a FRACTRAN program needs a starting value",
            ("put a positive starting integer before the fractions, for example 2 3/2"),
        )
    start = _product(tokens[0][1])
    if start <= 0:
        raise syntax_error(
            "a FRACTRAN starting value must be positive",
            "use a starting integer greater than zero",
        )
    fractions = []
    for _offset, token in tokens[1:]:
        head, slash, tail = token.partition("/")
        numerator = _product(head)
        denominator = _product(tail) if slash else 1
        if denominator == 0:
            raise syntax_error(
                f"FRACTRAN fraction {token!r} divides by zero",
                "use a nonzero denominator, for example 3/2",
            )
        if numerator <= 0:
            raise syntax_error(
                f"FRACTRAN fraction {token!r} is not positive",
                "use positive numerators and denominators",
            )
        fractions.append((numerator, denominator))
    return start, tuple(fractions), tuple(offset for offset, _token in tokens)


def _choose(value: int, fractions: tuple[_Fraction, ...]) -> int | None:
    """Return the index of the first fraction that keeps the value whole."""
    for index, (numerator, denominator) in enumerate(fractions):
        if value * numerator % denominator == 0:
            return index
    return None


def _advance(
    state: _State, fractions: tuple[_Fraction, ...], index: int | None
) -> tuple[_State, int | None]:
    """Return the state after one step, and the value to print.

    Pure.  ``index`` is ``None`` when no fraction divides, which is the step
    that prints the result rather than one that multiplies.
    """
    value, printed = state
    if index is None:
        return (value, True), None if printed else value
    numerator, denominator = fractions[index]
    return (value * numerator // denominator, printed), None


def _advance_sparse(
    state: tuple[Factors, bool], index: Index, choice: int | None
) -> tuple[tuple[Factors, bool], int | None]:
    """Return the next immutable sparse exponents and any final value."""
    factors, printed = state
    if choice is None:
        return (factors, True), None if printed else integer(factors)
    return (advance(factors, index.rules[choice][1]), printed), None


def _advance_indexed(
    value: Mapping[int, int], index: Index, choice: int | None, *, printed: bool = False
) -> tuple[bool, FactorWrites, int | None]:
    """Return the print flag, exponent edits, and any final value.

    The borrowed exponent map is read-only; the shell applies edits and
    updates its guard indexes without copying every exponent per command.
    """
    if choice is None:
        return True, (), None if printed else integer(tuple(value.items()))
    return printed, factor_writes(value, index.rules[choice][1]), None


_WORKSPACE_MODEL = WorkspaceModel(
    "fractran-v1", ("register", "printed", "input_cursor")
)


type _Image = Index | tuple[int, tuple[_Fraction, ...], tuple[int, ...]]


def _prepare_source(code: str) -> _Image:
    index = compile_index(code)
    return _parse(code) if index is None else index


class _Machine:
    """The run state: one integer, against a fixed list of fractions."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        image = _prepare_source(code) if isinstance(code, str) else code
        self._index = image if isinstance(image, Index) else None
        # Sparse rule/state ratios stay on scans; dense bases avoid tuple copying.
        self._cursor = (
            Cursor(self._index)
            if self._index is not None
            and len(self._index.rules)
            <= _RULES_PER_PRIME * max(1, len(self._index.initial))
            else None
        )
        self._scan_factors = () if self._index is None else self._index.initial
        self._fractions: tuple[_Fraction, ...] | None = None
        self._integer = 1
        if isinstance(image, Index):
            self.offsets = image.offsets
        else:
            self._integer, self._fractions, self.offsets = image
        self.inspections = 0
        self._selected_revision = -1
        self._selected_for: int | Factors | None = None
        self._selected: int | None = None
        self.io = io
        self.printed = False
        self._writer = _BufferedOutput()
        self._pending_result: tuple[int, str] | None = None

    @property
    def _factors(self) -> Factors:
        """Return the canonical debug view without copying during transitions."""
        return (
            self._scan_factors
            if self._cursor is None
            else tuple(sorted(self._cursor.value.items()))
        )

    @property
    def value(self) -> int:
        """The exact integer; materialized only when a caller requests it."""
        if self._index is None:
            return self._integer
        return integer(
            self._scan_factors
            if self._cursor is None
            else tuple(self._cursor.value.items())
        )

    @property
    def fractions(self) -> tuple[_Fraction, ...]:
        """The exact fractions, retaining the literal machine's debug interface."""
        if self._fractions is None:
            self._fractions = tuple(
                (integer(numerator), integer(denominator))
                for numerator, denominator in cast(Index, self._index).literal
            )
        return self._fractions

    def _next(self) -> int | None:
        if self._cursor is not None:
            if self._selected_revision != self._cursor.version:
                self._selected, probes = self._cursor.choose()
                self.inspections += probes
                self._selected_revision = self._cursor.version
            return self._selected
        state = self._integer if self._index is None else self._scan_factors
        if state != self._selected_for:
            if self._index is None:
                self._selected = _choose(self._integer, self.fractions)
            else:
                self._selected, probes = self._index.choose(self._scan_factors)
                self.inspections += probes
            self._selected_for = state
        return self._selected

    @property
    def halted(self) -> bool:
        """Whether no fraction divides the value any more."""
        return self.printed and self._next() is None

    #: The position is the offset of the fraction about to fire, on the
    #: source the caller handed in.
    ip_shape = "offset"

    @property
    def ip(self) -> int | None:
        index = self._next()
        return None if index is None else self.offsets[index + 1]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the logical numeric representation, excluding evaluator indexes."""
        if self._index is None:
            register = WorkspaceVariant("integer", (self._integer,))
        else:
            entries = (
                self._scan_factors
                if self._cursor is None
                else self._cursor.value.items()
            )
            register = WorkspaceVariant(
                "prime_exponents", (frozenset((p, e) for p, e in entries if e),)
            )
        accepted = self._writer.accepted
        printed = (
            WorkspaceVariant("pending_output", (self.printed, accepted))
            if accepted
            else self.printed
        )
        return _WORKSPACE_MODEL.capture(
            register=register, printed=printed, input_cursor=self.io.progress()
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (
            self._integer if self._index is None else self._factors,
            self.printed,
            self.io.progress(),
        )
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def _write_result(self, value: int, text: str | None = None) -> None:
        io = self.io
        if isinstance(io, ScriptedIO):
            if text is None:
                text = format_integer(value)
                self._pending_result = value, text
            self._writer.write(io, text, first=lambda: io.print_num(value))
            self._pending_result = None
        else:
            io.print_num(value)
        self.printed = True

    def step(self) -> None:
        """Fire one fraction, or print the final value and stop.

        The print is a step of its own, so that ``halted`` is false until it
        has happened: a stepping caller that stopped at the last
        multiplication would otherwise see no result at all.
        """
        if self.halted:
            return
        index = self._next()
        if index is None and self._pending_result is not None:
            self._write_result(*self._pending_result)
            return
        if self._index is None:
            (self._integer, _), out = _advance(
                (self._integer, self.printed), self.fractions, index
            )
        elif self._cursor is None:
            (self._scan_factors, _), out = _advance_sparse(
                (self._scan_factors, self.printed), self._index, index
            )
        else:
            _, writes, out = _advance_indexed(
                self._cursor.value, self._index, index, printed=self.printed
            )
            if index is not None:
                self._cursor.apply(index, writes)
        if out is not None:
            self._write_result(out)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the parsed rules and build fresh execution state."""
    source = require_text_source(source, options, "FRACTRAN")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a FRACTRAN program, printing the value it ends on."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a FRACTRAN program, printing the value it ends on."""
    _execute(code, io)
