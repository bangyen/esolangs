"""Interpreter for 3x.

Syntax and execution:
    A stack language over exact rationals.  ``3`` pushes 3, ``x`` replaces
    ``a, b, c`` (c on top) with ``(c-b)/a``, ``?`` reads a rational, ``!``
    pops and prints (integer when whole), ``v`` stores the top under a popped
    key, ``^`` pushes a key's value (3 if unset), ``#`` swaps, ``(``/``)``
    loop while the top is nonzero, ``[`` prints the literal up to ``]``.

Input/output:
    Input numbers are whitespace-delimited integer or fraction tokens; the
    spec does not define delimiters.  ``?`` at EOF raises (the cross-check
    exits 3).

Errors:
    ProgramError: ``?`` reads anything but an integer or fraction (nonzero
    denominator), and any other malformed program.
    InputExhaustedError: ``?`` at EOF.
    HaltError: underflow, an unmatched ``(``, a stray ``)`` that jumps,
        division by zero.

Decisions:
    * ``[`` with no ``]`` prints nothing (the rest runs as code) and a stray
      ``]`` is ignored, the wiki naming neither.
    * The page's multiply, marked "Potentially incorrect", prints 0 for 3 and
      4, as it does under an independent reading of the command table; the
      Talk page's corrected multiply prints 12.
    * ``!`` prints with no separator, a non-integer as ``n/d`` in lowest
      terms; ``?`` reads a signed integer or ``n/d``, not a decimal.
    * A stray ``)`` halts only when it would jump (``333x)!`` prints 0).
    * Other characters are comments and take no step: the cursor passes
      them with the command before.  ``]`` is a command (a literal's end),
      so a stray one takes its step and does nothing.
    * A literal ends at its first ``]``, and brackets inside it do not count
      for loop matching.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from fractions import Fraction
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.three_x.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import (
    WorkspaceModel,
    WorkspaceSnapshot,
    pending_output_cursor,
)
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.comments import next_commands
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.source_hints import syntax_error

#: The value ``^`` yields for a key never assigned.
_UNSET = Fraction(3)

#: Debugger and proof states use bindings sorted by their rational keys.
type _Core = tuple[int, tuple[Fraction, ...], Stack[int]]
type _Bindings = tuple[tuple[Fraction, Fraction], ...]
type _State = tuple[
    int,
    tuple[Fraction, ...],
    tuple[int, ...],
    _Bindings,
]

#: How many stack items each command needs.  ``x`` takes three, the two
#: two-item commands take two, and the rest of the popping commands take
#: one.  A command absent from this mapping needs none.
_NEEDS = {"x": 3, "v": 2, "#": 2, "!": 1, "^": 1, "(": 1, ")": 1}


# Transfer a block at a time so a push/pop pair at the boundary stays cheap.
_WINDOW = 16

_STRUCTURE = re.compile(r"[\[()]")


#: The page's commands; every other character is a comment.
COMMANDS = "3x?!v^#()[]"

#: Source, literal and loop ends, and the comment-skipping table (``None``
#: when the source has no comment).
type _Image = tuple[str, Mapping[int, int], tuple[int, ...] | None]


def _prepare_source(code: str) -> _Image:
    """Index the ends of literals and loops without raising on missing ends."""
    ends: dict[int, int] = {}
    stack: list[int] = []
    at = 0
    can_close_literal = True
    while mark := _STRUCTURE.search(code, at):
        index = mark.start()
        at = mark.end()
        char = mark[0]
        if char == "[":
            if can_close_literal:
                close = code.find("]", at)
                if close == -1:
                    # Later literal openers cannot have a closer either.
                    can_close_literal = False
                else:
                    ends[index] = close
                    at = close + 1
        elif char == "(":
            stack.append(index)
        elif stack:
            ends[stack.pop()] = index
    return code, MappingProxyType(ends), next_commands(code, COMMANDS)


# Input tokens are integers or fractions with an unsigned denominator.
_RATIONAL = re.compile(r"^[+-]?\d+(?:/\d+)?$")


def _rational(text: str) -> Fraction:
    """Read a decimal integer or a fraction with an unsigned denominator."""
    if _RATIONAL.fullmatch(text):
        numerator, slash, denominator = text.partition("/")
        if not slash:
            return Fraction(parse_integer(numerator))
        divisor = parse_integer(denominator)
        if divisor:
            return Fraction(parse_integer(numerator), divisor)
    raise syntax_error(
        "input must be an integer or a fraction",
        "supply a decimal integer or a fraction with nonzero denominator, "
        "for example 3/2",
    )


_WORKSPACE_MODEL = WorkspaceModel(
    "three-x-v1",
    ("instruction", "operands", "loop_returns", "variables", "input_cursor"),
)


class _Machine:
    """Per-run 3x state: the code, stack, jump stack, variables, and cursor."""

    def __init__(self, code: str | _Image, io: IO) -> None:
        """Store ``code`` and start with an empty stack and no variables."""
        self.io = io
        self._rejected = RejectedInput()
        self._writer = _BufferedOutput()
        self.code, ends, skip = (
            (code, None, next_commands(code, COMMANDS))
            if isinstance(code, str)
            else code
        )
        self.ends: Mapping[int, int] | None = ends
        #: Comments take no step; ``None`` when the source has none.
        self._skip = skip
        # ``halted`` is read twice per command -- once by ``run``'s loop and
        # once by ``step``'s guard -- so the length is taken once here.
        self.size = len(self.code)
        self._first_unclosed_literal = self.size
        self._prefix: list[Fraction] = []
        self._core: _Core = (0 if skip is None else skip[0], (), None)
        self._bindings: dict[Fraction, Fraction] = {}
        self._ordered: _Bindings | None = ()

    # The language's own names.  They are views on the current state rather
    # than fields of their own, so there is one place a step can change.

    @property
    def state(self) -> _State:
        return self.ind, self.stack, self.jumps, self._ordered_bindings()

    @state.setter
    def state(self, state: _State) -> None:
        ind, stack, jumps, variables = state
        self._prefix = list(stack[:-_WINDOW])
        self._core = ind, stack[-_WINDOW:], from_values(jumps)
        self._bindings = dict(variables)
        self._ordered = None

    @property
    def ind(self) -> int:
        return self._core[0]

    @property
    def stack(self) -> tuple[Fraction, ...]:
        """The operand stack, bottom first."""
        return (*self._prefix, *self._core[1]) if self._prefix else self._core[1]

    @property
    def jumps(self) -> tuple[int, ...]:
        """The pending loop returns."""
        return values(self._core[2])

    @property
    def variables(self) -> dict[Fraction, Fraction]:
        """The bindings, by key."""
        return dict(self._ordered_bindings())

    def _ordered_bindings(self) -> _Bindings:
        if self._ordered is None:
            self._ordered = tuple(sorted(self._bindings.items()))
        return self._ordered

    @property
    def halted(self) -> bool:
        """Whether the cursor has reached the end of the code."""
        return self._core[0] >= self.size

    # The VM's language-shaped view: the store *is* the stack, so ``memory``
    # is empty.  ``stack`` above is the view.

    @property
    def ip(self) -> int:
        """The code cursor."""
        return self._core[0]

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture semantic components independently of storage and cycle grouping."""
        cursor = self._rejected.cursor(self.io.progress())
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            instruction=self._core[0],
            operands=self.stack,
            loop_returns=self.jumps,
            variables=frozenset(self._bindings.items()),
            input_cursor=pending_output_cursor(cursor, accepted),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        # ?(!?)! can revisit this state while consuming 1 1 0; the input
        # cursor separates the repeat from the later zero that ends the loop.
        boundary = self._rejected.snapshot((*self.state, self.io.progress()))
        return self._writer.snapshot(boundary)

    def step(self) -> None:
        """Execute one command, advancing (or jumping) the cursor."""
        if self.halted:
            return
        ind, stack, jumps = self._core
        char = self.code[ind]
        need = _NEEDS.get(char, 0)
        if len(stack) < need and self._prefix:
            stack = (*self._prefix[-_WINDOW:], *stack)
            del self._prefix[-_WINDOW:]
            self._core = ind, stack, jumps
        if len(stack) < need:
            raise HaltError(
                "empty stack",
                hint="push a value before reading or removing the stack top",
            )
        if char == "x" and stack[-3] == 0:
            # ``x`` divides by the third item, so a zero there faults before
            # anything is popped.
            raise HaltError(
                "division by zero", hint="ensure the divisor is nonzero before dividing"
            )
        if char == ")" and stack[-1] != 0 and not jumps:
            raise HaltError(
                "unmatched )",
                hint="pair each loop or group opener with its corresponding closer",
            )
        value = None
        target = None
        if char == "(":
            # Matchedness is settled on entry, whichever way the top goes:
            # a loop entered on a nonzero top otherwise ran off the end of
            # the code and halted as if its body had finished.
            # One-shot runs can print literals without building an index.
            if self.ends is None:
                _, self.ends, _ = _prepare_source(self.code)
            match = self.ends.get(ind)
            if match is None:
                # The original's scan walked the cursor to the end before
                # noticing, so a caller catching the error sees that.
                self._core = (self.size, stack, jumps)
                raise HaltError(
                    "unmatched (",
                    hint="pair each loop or group opener with its corresponding closer",
                )
            if stack[-1] == 0:
                target = match
        elif char == "?":
            value = self._rejected.read(
                self.io, lambda: _rational(self.io.input_token().strip())
            )
        elif char == "!":
            self._print_number(stack[-1])
        elif char == "[":
            if self.ends is not None:
                target = self.ends.get(ind)
            elif ind < self._first_unclosed_literal:
                close = self.code.find("]", ind + 1)
                if close == -1:
                    self._first_unclosed_literal = ind
                else:
                    target = close
            self._print_text("" if target is None else self.code[ind + 1 : target])
        if char == "v":
            self._bindings[stack[-2]] = stack[-1]
            self._ordered = None
        elif char == "^":
            value = self._bindings.get(stack[-1], _UNSET)
        core = _tick(self._core, char, value, target)
        if (skip := self._skip) is not None:
            core = skip[core[0]], core[1], core[2]
        if len(core[1]) > 2 * _WINDOW:
            ind, stack, jumps = core
            self._prefix.extend(stack[:_WINDOW])
            core = ind, stack[_WINDOW:], jumps
        self._core = core

    def _print_number(self, top: Fraction) -> None:
        if top.denominator == 1:
            io = self.io
            number = top.numerator
            if isinstance(io, ScriptedIO):
                self._writer.write(
                    io, format_integer(number), first=lambda: io.print_num(number)
                )
            else:
                io.print_num(number)
        else:
            numerator = format_integer(top.numerator)
            denominator = format_integer(top.denominator)
            self._print_text(f"{numerator}/{denominator}")

    def _print_text(self, text: str) -> None:
        if isinstance(self.io, ScriptedIO):
            self._writer.write(self.io, text)
        else:
            self.io.print_str(text)


# :func:`_advance` is a pure, total transition over an immutable ``_State``; ``_NEEDS``
# and the source index let the shell reject underflow and unmatched brackets first, and
# the shell checks the zero divisor.  :class:`_Machine` rebinds one state per
# ``step()``.
def _advance(
    state: _State,
    code: str,
    value: Fraction | None = None,
    target: int | None = None,
) -> _State:
    """Return the state after executing the command at the cursor.

    Total: the shell has rejected every error case, read ``?``'s ``value``
    and resolved forward jumps and literal ends.  ``)`` on a nonzero top jumps to the
    matching ``(``'s index so the shared increment lands on the body.
    """
    ind, stack, jumps, variables = state
    char = code[ind]
    if char in {"v", "^"}:
        bindings = dict(variables)
        if char == "v":
            bindings[stack[-2]] = stack[-1]
            variables = tuple(sorted(bindings.items()))
        else:
            value = bindings.get(stack[-1], _UNSET)
    ind, stack, pending = _tick((ind, stack, from_values(jumps)), char, value, target)
    skip = next_commands(code, COMMANDS)
    return ind if skip is None else skip[ind], stack, values(pending), variables


def _tick(core: _Core, char: str, value: Fraction | None, target: int | None) -> _Core:
    """Advance the operands and loop cursor with input or lookup already resolved."""
    ind, stack, jumps = core
    if char == "3":
        stack = (*stack, Fraction(3))
    elif char == "x":
        a, b, c = stack[-3], stack[-2], stack[-1]
        stack = (*stack[:-3], (c - b) / a)
    elif char == "?":
        stack = (*stack, value if value is not None else Fraction(0))
    elif char == "!":
        stack = stack[:-1]
    elif char == "v":
        stack = stack[:-2]
    elif char == "^":
        assert value is not None
        stack = (*stack[:-1], value)
    elif char == "#":
        stack = (*stack[:-2], stack[-1], stack[-2])
    elif char == "(":
        if stack[-1] != 0:
            jumps = ind, jumps
        elif target is not None:
            ind = target
    elif char == ")":
        if stack[-1] != 0:
            assert jumps is not None
            ind = jumps[0]
        elif jumps:
            jumps = jumps[1]
    elif char == "[" and target is not None:
        ind = target
    return ind + 1, stack, jumps


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain source and bracket offsets for each invocation."""
    source = require_text_source(source, options, "three_x")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _Image, io: IO) -> CompletionReport:
    """Run a 3x program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a 3x program."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
