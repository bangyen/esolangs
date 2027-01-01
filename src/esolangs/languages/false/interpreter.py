r"""Interpreter for FALSE.

Syntax and execution:
    Wouter van Oortmerssen's 1993 stack language: digits push, ``'c`` pushes a
    character, ``$%\@`` and ``O`` (``ø``) shuffle the stack, ``+-*/_`` and
    ``&|~`` compute, ``>`` and ``=`` compare with ``-1`` for true, ``a``-``z``
    push a variable reference that ``:`` stores into and ``;`` reads back,
    ``[...]`` pushes a lambda that ``!`` runs, ``?`` runs on a true flag and
    ``#`` drives as ``[cond][body]#``, ``.`` prints a number, ``,`` a
    character, ``"..."`` a string, ``^`` reads one, ``B`` (``ß``) flushes and
    ``{...}`` is a comment.

    Integers wrap to signed 32 bits, the width the specification gives ("all
    variables (and also stack-items) are 32bits").  A lambda is a span into
    the source rather than a copied string, so ``ip`` stays a real offset
    even inside one.

Input/output:
    ``^`` consumes the next Unicode character, including newlines; end of
    input is the spec's ``-1``, which the shell reaches by catching the
    port's ``EOFError``.  Raising instead would crash the reference's own cat
    loop, which tests ``^`` against ``-1``.

Errors:
    ProgramError: An unterminated ``[``, ``"`` or ``{``, a ``]`` that closes
    nothing, and a ``'`` at the end of the source.
    HaltError: Popping an empty stack, dividing by zero, running a number as
    a lambda, computing on a lambda, reading an unset variable, ``ø`` past
    the stack or below zero, and ``:`` or ``;`` on a number outside 0..25.

Decisions:
    * ``O`` and ``B`` are accepted as ASCII spellings of ``ø`` and ``ß``,
      which the spec's table does not list: the commands are non-ASCII, and
      a source that cannot carry one has no other way to write it.
    * ``/`` truncates toward zero, as C and the 68000 the language was
      written on do.
    * Values left on the stack at the end are not an error, as in the 68000
      compiler (Wouter's portable interpreter reports them).
    * ``,`` writes the low byte of its value ("write a character" gives no
      width), so ``8364,`` prints ``¬``; ``^`` reads whole Unicode characters.
    * `` ` `` (inline 68000 code) is ignored and pops nothing.
    * ``ø`` counts from zero, so ``0ø`` is ``$``: the description ("dup the
      nth stack item") does not say where the count starts.
    * A variable read before it is stored raises, since the spec gives no
      initial value.
    * A character that is no command is ignored like whitespace; the spec is
      silent about the rest.
    * Whitespace, any other non-command and a ``{...}`` comment take no step
      (docs/limitations.md): the frame's cursor passes them with the
      command before, or on entering a lambda.  `` ` `` and ``ß``/``B`` are
      the spec's commands, so each takes its step though it does nothing.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from functools import partial
from operator import add, and_, mul, or_, sub
from string import ascii_lowercase
from types import MappingProxyType
from typing import Any

from esolangs.exceptions import HaltError
from esolangs.languages.false.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime._validate import require_text_source
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import trunc_div, wrap_int32
from esolangs.runtime.source_hints import syntax_error

_LETTERS = ascii_lowercase
_VARS = len(_LETTERS)


@dataclass(frozen=True)
class _Lambda:
    """A ``[...]`` body, as the half-open span of source it occupies."""

    start: int
    end: int


#: A stack or variable value: a wrapped integer, or a lambda's span.
type _Value = int | _Lambda


@dataclass(frozen=True)
class _Frame:
    """One running body: the program itself, or a ``!``/``?`` lambda."""

    pc: int
    end: int


@dataclass(frozen=True)
class _Loop(_Frame):
    """One pass of a ``[cond][body]#``, carrying both spans.

    A subclass rather than two optional fields on :class:`_Frame`: the pass
    that finishes has to push the next one, so it needs both spans, and
    making that a separate type is what lets the reader -- and the checker --
    see that a loop frame always has them.
    """

    cond: _Lambda
    body: _Lambda
    #: Whether this pass is running the condition rather than the body.
    testing: bool = True


#: The whole run as an immutable value: the stack, the 26 variables, and
#: the frame stack.  ``None`` in the variables is "never stored", which
#: halts rather than reading as zero -- the reference leaves the slot
#: uninitialized, so a program that reads one has no defined value to get.
type _State = tuple[tuple[_Value, ...], tuple[_Value | None, ...], tuple[_Frame, ...]]
#: The working form keeps the frames as a linked stack, top first, so a step
#: touches only the running frame and never copies the ones it returns to.
type _Core = tuple[Stack[_Value], tuple[_Value | None, ...], Stack[_Frame]]

#: What one step may hand back for the shell to write.
type _Effect = tuple[str, int | str] | None


def _closers(code: str) -> dict[int, int]:
    """Return each ``[``'s index mapped to its matching ``]``.

    One pass, because the nesting has to be read through the constructs
    that quote a bracket: ``{}`` comments, ``"`` strings and ``'c``.
    Scanning for brackets alone made ``{[}`` an unterminated lambda.
    """
    open_indices: list[int] = []
    pairs: dict[int, int] = {}
    index = 0
    while index < len(code):
        char = code[index]
        if char == "'":
            if index + 1 >= len(code):
                raise syntax_error(
                    "a FALSE source cannot end in a quote, which takes the "
                    "character after it",
                    "follow ' with the literal character, for example 'A",
                )
            index += 2
            continue
        if char in '{"':
            closer = "}" if char == "{" else '"'
            found = code.find(closer, index + 1)
            if found < 0:
                raise syntax_error(
                    f"unterminated {char!r} in a FALSE program",
                    (
                        "close the quoted string or brace comment with its matching "
                        "delimiter"
                    ),
                )
            index = found + 1
            continue
        if char == "[":
            open_indices.append(index)
        elif char == "]":
            if not open_indices:
                raise syntax_error(
                    "a FALSE ']' closes a '[' that is not there",
                    "put [ before this ] to open a lambda",
                )
            pairs[open_indices.pop()] = index
        index += 1
    if open_indices:
        raise syntax_error(
            "unterminated '[' in a FALSE program", "close the lambda with ]"
        )
    return pairs


#: The spec's command characters.  ``'`` and ``"`` open a character and a
#: string literal; ``{`` opens a comment, which :func:`_skip_table` treats as
#: no command at all.
_COMMANDS = frozenset("0123456789'\"[]$%\\@øO_~+-*/&|>=:;!?#.,^ßB`" + ascii_lowercase)


def _skip_table(code: str) -> tuple[int, ...] | None:
    """Map each position to the first command at or after it (comments take no step).

    Read as :func:`_closers` reads: a ``'c`` and a string's text are never
    comments, a ``{...}`` always is.  ``None`` when the source has no comment.
    """
    comment = [False] * len(code)
    index = 0
    while index < len(code):
        char = code[index]
        if char == "'":
            index += 2
            continue
        if char == '"':
            index = code.index('"', index + 1) + 1
            continue
        if char == "{":
            stop = code.index("}", index) + 1
            comment[index:stop] = [True] * (stop - index)
            index = stop
            continue
        comment[index] = char not in _COMMANDS
        index += 1
    if not any(comment):
        return None
    table = [len(code)] * (len(code) + 1)
    for at in range(len(code) - 1, -1, -1):
        table[at] = table[at + 1] if comment[at] else at
    return tuple(table)


def _pass_comments(state: _Core, skip: tuple[int, ...] | None) -> _Core:
    """Move the running frame past comments, retiring frames that run out.

    ``state`` itself, not finalized, when the running frame stands on a
    command, so a comment-free source keeps the exact states it had.  A
    finalize that would raise (a ``#`` flag missing) is left to the next
    step, where it raised before.
    """
    if skip is None:
        return state
    result = state
    while True:
        try:
            ready = _finalize(result)
        except HaltError:
            return result
        stack, variables, frames = ready
        if not frames:
            return result
        frame, below = frames
        target = min(skip[frame.pc], frame.end)
        if target == frame.pc:
            return result
        result = (stack, variables, (_at(frame, target), below))


def _pop(stack: Stack[_Value]) -> tuple[_Value, Stack[_Value]]:
    """Return the top of ``stack`` and the rest, halting when it is empty."""
    if not stack:
        raise HaltError(
            "the stack is empty, so there is nothing to pop",
            hint="push a value before reading or removing the stack top",
        )
    return stack


def _number(value: _Value, what: str) -> int:
    """Return ``value`` as an integer, halting when it is a lambda."""
    if isinstance(value, _Lambda):
        raise HaltError(
            f"{what} needs a number, but that stack entry is a lambda",
            hint="push a number rather than a lambda for this operation",
        )
    return value


def _variable(value: _Value) -> int:
    """Return the variable index ``value`` names, halting when it is not one."""
    index = _number(value, "a variable reference")
    if not 0 <= index < _VARS:
        raise HaltError(
            f"{index} is not one of FALSE's 26 variable references",
            hint="use a variable reference from a through z",
        )
    return index


def _literal(code: str, pc: int, end: int) -> tuple[int, int]:
    """Return the integer literal starting at ``pc``, and the index past it."""
    stop = pc
    value = 0
    while stop < end and "0" <= code[stop] <= "9":
        # Bounded accumulation avoids Python's decimal conversion limit.
        value = wrap_int32(value * 10 + int(code[stop]))
        stop += 1
    return value, stop


_WRAPPED = {"+": add, "-": sub, "*": mul, "&": and_, "|": or_}


def _binary(char: str, stack: Stack[_Value]) -> Stack[_Value]:
    """Return ``stack`` with the top two replaced by ``char``'s result."""
    right, rest = _pop(stack)
    left, rest = _pop(rest)
    two = _number(right, f"{char!r}")
    one = _number(left, f"{char!r}")
    if char in _WRAPPED:
        return (wrap_int32(_WRAPPED[char](one, two)), rest)
    if char == "/":
        if two == 0:
            raise HaltError(
                "FALSE divides by zero here",
                hint="ensure the divisor is nonzero before dividing",
            )
        return (wrap_int32(trunc_div(one, two)), rest)
    if char == ">":
        return (-1 if one > two else 0, rest)
    # The caller admits only the eight operators above and ``=``.
    return (-1 if one == two else 0, rest)


def _at(frame: _Frame, pc: int) -> _Frame:
    """Return ``frame`` with its cursor moved to ``pc``, keeping its kind."""
    return replace(frame, pc=pc)


def _pass(loop: _Loop, *, testing: bool) -> _Loop:
    """Return the loop's next pass: its condition, or its body."""
    span = loop.cond if testing else loop.body
    return _Loop(span.start, span.end, loop.cond, loop.body, testing)


def _finalize(state: _Core) -> _Core:
    """Retire finished frames, re-arming a ``#`` that has another pass.

    A ``cond`` frame that ran out has left its flag on the stack: a true
    one pushes the body, a false one ends the loop.  A finished ``body``
    frame pushes the condition again.
    """
    stack, variables, frames = state
    while frames and frames[0].pc >= frames[0].end:
        frame, frames = frames
        if not isinstance(frame, _Loop):
            continue
        if frame.testing:
            flag, stack = _pop(stack)
            if _number(flag, "'#'"):
                frames = (_pass(frame, testing=False), frames)
        else:
            frames = (_pass(frame, testing=True), frames)
    return (stack, variables, frames)


@dataclass(frozen=True)
class _Dispatch:
    """Everything one command handler needs: the finalized state, split."""

    code: str
    closers: Mapping[int, int]
    frame: _Frame
    #: The frames under ``frame``, which a step never touches.
    below: Stack[_Frame]
    stack: Stack[_Value]
    variables: tuple[_Value | None, ...]

    @property
    def char(self) -> str:
        """The command character the top frame is parked on."""
        return self.code[self.frame.pc]

    def go(
        self,
        new_stack: Stack[_Value],
        pc: int | None = None,
        *,
        variables: tuple[_Value | None, ...] | None = None,
        push: tuple[_Frame, ...] = (),
    ) -> _Core:
        """Return the state with this frame at ``pc`` (default next), ``push`` above."""
        frames: Stack[_Frame] = (
            _at(self.frame, self.frame.pc + 1 if pc is None else pc),
            self.below,
        )
        for frame in push:
            frames = (frame, frames)
        return (new_stack, self.variables if variables is None else variables, frames)


def _literal_step(step: _Dispatch) -> tuple[_Core, _Effect] | None:
    """Handle the commands that push a literal, a lambda or a variable ref."""
    char, code, frame = step.char, step.code, step.frame
    if "0" <= char <= "9":
        value, stop = _literal(code, frame.pc, frame.end)
        return step.go((value, step.stack), stop), None
    if char == "'":
        return step.go((ord(code[frame.pc + 1]), step.stack), frame.pc + 2), None
    if char == "{":
        stop = code.index("}", frame.pc) + 1
        return step.go(step.stack, stop), None
    if char == '"':
        stop = code.index('"', frame.pc + 1)
        return step.go(step.stack, stop + 1), ("str", code[frame.pc + 1 : stop])
    if char == "[":
        stop = step.closers[frame.pc]
        return step.go((_Lambda(frame.pc + 1, stop), step.stack), stop + 1), None
    if char in _LETTERS:
        return step.go((_LETTERS.index(char), step.stack)), None
    return None


def _stack_step(step: _Dispatch) -> tuple[_Core, _Effect] | None:
    """Handle the stack shufflers and the two unary operators."""
    char, stack = step.char, step.stack
    if char == "$":
        top, _rest = _pop(stack)
        return step.go((top, stack)), None
    if char == "%":
        _top, rest = _pop(stack)
        return step.go(rest), None
    if char == "\\":
        two, rest = _pop(stack)
        one, rest = _pop(rest)
        return step.go((one, (two, rest))), None
    if char == "@":
        three, rest = _pop(stack)
        two, rest = _pop(rest)
        one, rest = _pop(rest)
        return step.go((one, (three, (two, rest)))), None
    if char in "øO":
        depth, rest = _pop(stack)
        index = _number(depth, "'ø'")
        selected = rest
        for _ in range(index):
            if selected is None:
                break
            selected = selected[1]
        if index < 0 or selected is None:
            raise HaltError(
                f"'ø' asks for stack entry {index}, which is not there",
                hint="push enough values for the requested stack depth",
            )
        return step.go((selected[0], rest)), None
    if char == "_":
        top, rest = _pop(stack)
        return step.go((wrap_int32(-_number(top, "'_'")), rest)), None
    if char == "~":
        top, rest = _pop(stack)
        return step.go((wrap_int32(~_number(top, "'~'")), rest)), None
    return None


def _operator_step(step: _Dispatch) -> tuple[_Core, _Effect] | None:
    """Handle the binary operators and variable store (``:``) and fetch (``;``)."""
    char, stack = step.char, step.stack
    if char in "+-*/&|>=":
        return step.go(_binary(char, stack)), None
    if char == ":":
        reference, rest = _pop(stack)
        # Not ``value``: that name holds the integer literal above, and one
        # binding cannot be both an int and a lambda.
        stored, rest = _pop(rest)
        index = _variable(reference)
        return step.go(
            rest,
            variables=(*step.variables[:index], stored, *step.variables[index + 1 :]),
        ), None
    if char == ";":
        reference, rest = _pop(stack)
        index = _variable(reference)
        fetched = step.variables[index]
        if fetched is None:
            raise HaltError(
                f"FALSE variable {_LETTERS[index]!r} was read before it was stored",
                hint="store a value in the variable before reading it",
            )
        return step.go((fetched, rest)), None
    return None


def _control_step(step: _Dispatch) -> tuple[_Core, _Effect] | None:
    """Handle the lambda runners: ``!``, ``?`` and the ``#`` loop driver."""
    char, stack = step.char, step.stack
    if char == "!":
        body, rest = _pop(stack)
        if not isinstance(body, _Lambda):
            raise HaltError(
                "'!' runs a lambda, but the top of the stack is a number",
                hint="push a lambda before invoking this operation",
            )
        return step.go(rest, push=(_Frame(body.start, body.end),)), None
    if char == "?":
        body, rest = _pop(stack)
        flag, rest = _pop(rest)
        if not isinstance(body, _Lambda):
            raise HaltError(
                "'?' runs a lambda, but the top of the stack is a number",
                hint="push a lambda before invoking this operation",
            )
        if _number(flag, "'?'"):
            return step.go(rest, push=(_Frame(body.start, body.end),)), None
        return step.go(rest), None
    if char == "#":
        body, rest = _pop(stack)
        cond, rest = _pop(rest)
        if not isinstance(body, _Lambda) or not isinstance(cond, _Lambda):
            raise HaltError(
                "'#' drives two lambdas, and one of these is a number",
                hint="push two lambdas for the loop condition and body",
            )
        loop = _Loop(cond.start, cond.end, cond, body)
        return step.go(rest, push=(loop,)), None
    return None


def _io_step(step: _Dispatch, char_input: int | None) -> tuple[_Core, _Effect]:
    """Handle the output commands, ``^``, and every ignored character."""
    char, stack = step.char, step.stack
    if char == ".":
        top, rest = _pop(stack)
        return step.go(rest), ("num", _number(top, "'.'"))
    if char == ",":
        top, rest = _pop(stack)
        return step.go(rest), ("char", _number(top, "','") & 0xFF)
    if char == "^":
        # The read already happened in the shell.  ``None`` is end of input,
        # which the spec answers with -1.
        value = -1 if char_input is None else char_input
        return step.go((value, stack)), None
    # ``ß``/``B`` flush a buffer this package does not have, and every other
    # character is ignored, as the reference's parser ignores whitespace.
    return step.go(stack), None


#: The command groups, in the order ``_advance`` offers each character to
#: them; the groups partition the command set, so the order only matters
#: in that ``_io_step`` -- the fallback -- runs last, outside this table.
_STEP_HANDLERS = (_literal_step, _stack_step, _operator_step, _control_step)


def _advance(
    state: _Core,
    code: str,
    closers: Mapping[int, int],
    char_input: int | None = None,
    skip: tuple[int, ...] | None = None,
) -> tuple[_Core, _Effect]:
    """Return the state after one command, and what to write.

    Pure: ``^``'s character code arrives as ``char_input`` and every write leaves as the
    effect, so the frame bookkeeping is testable without a port.  ``skip`` is
    :func:`_skip_table` of the source: the comments after the command are
    passed in the same step.
    """
    state = _finalize(state)
    stack, variables, frames = state
    if not frames:
        return state, None
    step = _Dispatch(code, closers, frames[0], frames[1], stack, variables)
    for handler in _STEP_HANDLERS:
        result = handler(step)
        if result is not None:
            return _pass_comments(result[0], skip), result[1]
    advanced, effect = _io_step(step, char_input)
    return _pass_comments(advanced, skip), effect


_WORKSPACE_MODEL = WorkspaceModel(
    "false-v1", ("stack", "variables", "frames", "input_cursor")
)


#: Source, lambda closers, and the comment-skipping table (``None`` when the
#: source has no comment).
type _SourceImage = tuple[str, Mapping[int, int], tuple[int, ...] | None]


def _prepare_source(code: str) -> _SourceImage:
    closers = MappingProxyType(_closers(code))
    return code, closers, _skip_table(code)


class _Machine:
    """The run state: the stack, the variables, and the frame stack."""

    #: ``^`` answers -1 at end of input, so an underfed program computes a
    #: different row rather than failing.  Declared because the public API
    #: reports it: a caller has to know its short stdin was not refused.
    eof_is_a_value = True

    def __init__(self, code: str | _SourceImage, io: IO) -> None:
        self.code, self.closers, self._skip = (
            _prepare_source(code) if isinstance(code, str) else code
        )
        self.io = io
        self._core: _Core = _pass_comments(
            (None, (None,) * _VARS, (_Frame(0, len(self.code)), None)), self._skip
        )
        self._writer = _BufferedOutput()

    @property
    def state(self) -> _State:
        stack, variables, frames = self._core
        return values(stack), variables, values(frames)

    @state.setter
    def state(self, state: _State) -> None:
        stack, variables, frames = state
        self._core = from_values(stack), variables, from_values(frames)

    @property
    def halted(self) -> bool:
        return not _finalize(self._core)[2]

    #: A lambda is a span into the source the caller handed in, so every
    #: frame's position is an offset on that text.
    ip_shape = "offset"

    @property
    def ip(self) -> int | None:
        frames = _finalize(self._core)[2]
        return frames[0].pc if frames else None

    @property
    def memory(self) -> list[int]:
        """The variables, with an unstored slot reading as zero."""
        return [
            0 if value is None else value
            for value in self._core[1]
            if not isinstance(value, _Lambda)
        ]

    @property
    def stack(self) -> list[object]:
        # Loop completion consumes its flag even when no command follows.
        return list(values(_finalize(self._core)[0]))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""

        def value(item: _Value | None) -> int | tuple[int, int] | None:
            return (item.start, item.end) if isinstance(item, _Lambda) else item

        frames = tuple(
            (frame.pc, frame.end, value(frame.cond), value(frame.body), frame.testing)
            if isinstance(frame, _Loop)
            else (frame.pc, frame.end)
            for frame in values(self._core[2])
        )
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            stack=tuple(value(item) for item in self.state[0]),
            variables=tuple(value(item) for item in self._core[1]),
            frames=(
                frames
                if accepted is None
                else WorkspaceVariant("pending_output", (frames, accepted))
            ),
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = (*self.state, self.io.progress())
        return self._writer.snapshot(boundary)

    def step(self) -> None:
        """Execute one command, with the reads and writes the transition asks."""
        state = _finalize(self._core)
        frames = state[2]
        if not frames:
            return
        char = self.code[frames[0].pc]
        char_input: int | None = None
        if char == "^":
            try:
                char_input = self.io.input_char()
            except EOFError:
                # ``^`` has an EOF value in the spec, so the port's raise is
                # caught and turned into it, as other interpreters here do for
                # their own languages.  Letting it escape made
                # the reference's own cat loop (``[^1_=~][,]#``) a crash.
                char_input = None
        advanced, effect = _advance(
            state, self.code, self.closers, char_input, self._skip
        )
        if effect is None:
            self._core = advanced
            return
        io = self.io
        kind, value = effect
        if kind == "num":
            number = int(value)
            text = str(number)
            first = partial(io.print_num, number)
        elif kind == "char":
            text = chr(int(value))
            first = partial(io.print_char, text)
        else:
            text = str(value)
            first = partial(io.print_str, text)
        if isinstance(io, ScriptedIO):
            self._writer.write(io, text, first=first)
        else:
            self._core = advanced
            first()
        self._core = advanced


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain source and jump targets with fresh invocation state."""
    source = require_text_source(source, options, "false")

    image = _prepare_source(source)
    return RuntimePlan(lambda io: _Machine(image, io), lambda io: _execute(image, io))


def _execute(code: str | _SourceImage, io: IO) -> CompletionReport:
    """Run a FALSE program."""
    machine = _Machine(code, io)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run a FALSE program."""
    _execute(code, io)


SNAPSHOT_RECORDS = (
    _Lambda,
    _Frame,
    _Loop,
)


if __name__ == "__main__":
    script_main(run)
