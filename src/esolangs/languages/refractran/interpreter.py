"""Interpreter for REFRACTRAN.

Syntax and execution:
    The first whitespace-delimited token is the positive initial integer; remaining
    tokens are positive fractions. Forward search multiplies by the current
    fraction, reverse search divides by it. An integral result replaces the value
    and reverses the search; otherwise the search continues unchanged. Moving
    past either end halts. For example, ``2 3/2`` halts at 3 in a reverse
    search, printed as ``Registers: 2^0 3^1`` and ``Search: reverse``.

Input/output:
    No input is read. At the halt the whole state prints, a line each: the
    integer as registers, ``Registers: 2^0 3^1``, then the search direction,
    ``Search: forward`` or ``Search: reverse``.

Errors:
    ProgramError: missing initial integer, malformed token, or nonpositive term.

Decisions:
    * The wiki supplies an initial integer but no file grammar: it precedes
      the fraction list. Products and nonnegative integer powers abbreviate
      that integer, as in ``2^3*3``. Fractions are decimal integer pairs.
    * The page has no I/O, so the final state is this package's output: the
      "program state integer", read as the page reads it, "the prime powers
      of the program state integer ... as being registers", and its "forward
      search" or "reverse search".  The registers are the primes the program
      names, every prime factor below 2**16 of a literal in its source, each
      ``p^k`` in increasing order, a power of 0 included; whatever the
      integer holds beyond them is one plain number at the end.  The current
      fraction is past the end the direction leaves by, so it is not printed.
    * Positive integers and fractions avoid zero division; comments start
      with ``#`` and end at newline, following the wiki's example convention.
    * Fractions are reduced, then tested as exact rationals ("results in an
      integer value"), so an unreduced ``6/6`` always fires: ``3 6/6 2/3``
      ends at 3, where the page's prime-power reading would give 2.
    * Placeholders (``@name``) are refused: every term is a decimal
      integer, a product of powers, or an integer pair.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from functools import cache
from typing import Any, NamedTuple

from esolangs.languages.refractran.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, _BufferedOutput, dump_text
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.source_hints import syntax_error

_FRACTION = re.compile("([0-9]+)/([0-9]+)")


class _State(NamedTuple):
    cursor: int
    value: int
    direction: int


type _Image = tuple[int, tuple[tuple[int, int], ...], tuple[int, ...], tuple[int, ...]]

#: Literals are factored by trial division up to here; a larger factor is
#: no register and stays in the plain remainder.
_FACTOR_BOUND = 1 << 16


@cache
def _registers(
    literals: tuple[int, ...],
) -> tuple[tuple[int, ...], int, tuple[str, ...]]:
    """Return the primes the literals name, ascending, their product, and texts.

    The texts are each prime's register at 0, ``p^0``, the dump's start.
    """
    primes = sorted(set().union(*map(_named_primes, literals)))
    return tuple(primes), math.prod(primes), tuple(f"{p}^0" for p in primes)


@cache
def _named_primes(literal: int) -> frozenset[int]:
    """Return the prime factors of ``literal`` below the bound."""
    primes, d = set(), 2
    while d < _FACTOR_BOUND and d * d <= literal:
        if literal % d == 0:
            primes.add(d)
            while literal % d == 0:
                literal //= d
        d += 1 + d % 2
    if 1 < literal < _FACTOR_BOUND:
        primes.add(literal)
    return frozenset(primes)


def _valuation(value: int, prime: int) -> tuple[int, int]:
    """Return ``(k, rest)`` with ``value == prime**k * rest``, rest not divisible."""
    powers = [prime]
    while value % powers[-1] == 0:
        value //= powers[-1]
        powers.append(powers[-1] * powers[-1])
    k = (1 << (len(powers) - 1)) - 1
    for at in range(len(powers) - 2, -1, -1):
        if value % powers[at] == 0:
            value //= powers[at]
            k += 1 << at
    return k, value


def _parse(code: str) -> _Image:
    """Return the initial integer, reduced fractions and source offsets."""
    clean = re.sub(r"#[^\r\n]*", lambda m: " " * len(m[0]), code)
    tokens = list(re.finditer(r"\S+", clean))
    if not tokens:
        raise syntax_error("REFRACTRAN needs an initial integer", "start with 1")
    initial = 1
    literals: list[int] = []
    for term in tokens[0][0].split("*"):
        match = re.fullmatch(r"([0-9]+)(?:\^([0-9]+))?", term)
        if match is None or not (base := parse_integer(match[1])):
            raise syntax_error("invalid initial integer", "use positive factors")
        initial *= base ** (parse_integer(match[2]) if match[2] is not None else 1)
        literals.append(base)
    fractions = []
    for token in tokens[1:]:
        match = _FRACTION.fullmatch(token[0])
        if (
            match is None
            or not (a := parse_integer(match[1]))
            or not (b := parse_integer(match[2]))
        ):
            raise syntax_error("invalid fraction", "use positive numerator/denominator")
        literals += (a, b)
        divisor = math.gcd(a, b)
        fractions.append((a // divisor, b // divisor))
    offsets = tuple(token.start() for token in tokens[1:])
    return initial, tuple(fractions), offsets, tuple(literals)


def _advance(state: _State, fractions: tuple[tuple[int, int], ...]) -> _State:
    """Return one search step, multiplying forward and dividing backward."""
    index, value, direction = state
    a, b = fractions[index]
    if direction < 0:
        a, b = b, a
    if value % b == 0:
        value = value // b * a
        direction = -direction
    return _State(index + direction, value, direction)


def _dump(state: _State, literals: tuple[int, ...]) -> str:
    """Return the final state: the integer as registers, then the direction."""
    primes, product, zeros = _registers(literals)
    rest, registers = state.value, list(zeros)
    # One gcd finds the registers above 0; the rest print 0 unexamined.
    held = math.gcd(rest, product)
    for at, prime in enumerate(primes):
        if held == 1:
            break
        if held % prime == 0:
            # Most registers hold a few: divide them out one at a time, and
            # leave a large power to the squaring search.
            rest, k = rest // prime, 1
            while k < 8 and rest % prime == 0:
                rest, k = rest // prime, k + 1
            if rest % prime == 0:
                more, rest = _valuation(rest, prime)
                k += more
            registers[at] = f"{prime}^{k}"
            held //= prime
    if rest > 1 or not registers:
        registers.append(format_integer(rest))
    search = "forward" if state.direction > 0 else "reverse"
    return dump_text(f"Registers: {' '.join(registers)}", f"Search: {search}")


_WORKSPACE_MODEL = WorkspaceModel(
    "refractran-v1", ("instruction", "integer", "direction", "printed", "input_cursor")
)


class _Machine:
    """The fraction cursor, direction and exact integer."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        value, self.fractions, self.offsets, self.literals = (
            _parse(code) if isinstance(code, str) else code
        )
        self.state = _State(0, value, 1)
        self.io = io
        self._writer = _BufferedOutput()
        self.printed = False

    @property
    def halted(self) -> bool:
        """Whether the search has exited and its final state was dumped."""
        return self.printed

    @property
    def ip(self) -> int | None:
        """The source offset of the fraction about to be inspected."""
        i = self.state.cursor
        return self.offsets[i] if 0 <= i < len(self.offsets) else None

    @property
    def memory(self) -> list[int]:
        """The exact integer and search direction."""
        return [self.state.value, self.state.direction]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=self.state.cursor,
            integer=self.state.value,
            direction=self.state.direction,
            printed=(
                WorkspaceVariant("pending_output", (self.printed, accepted))
                if accepted
                else self.printed
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return all mutable execution state and the input cursor."""
        boundary = (*self.state, self.printed, self.io.progress())
        accepted = self._writer.accepted
        return (*boundary, accepted) if accepted else boundary

    def step(self) -> None:
        """Inspect a fraction, or dump the final state after exiting the list."""
        if self.halted:
            return
        if not 0 <= self.state.cursor < len(self.fractions):
            self._writer.write(self.io, _dump(self.state, self.literals))
            self.printed = True
        else:
            self.state = _advance(self.state, self.fractions)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain parsed instructions and allocate state per invocation."""
    source = require_text_source(source, options, "REFRACTRAN")

    image = _parse(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run REFRACTRAN, dumping its final state."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run REFRACTRAN, dumping its final state."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
