r"""Interpreter for Super SNUSP.

Syntax:
    Super SNUSP is a grid language with a signed sparse tape and value stack.
    ``"`` starts rightward.  Absent one, the page says "Starts at bottom
    right": the IP starts rightward on the last line's last non-space character,
    the one reading under which the wiki's Cat (no ``\"``) copies its input.

Execution:
    The execution model is a pure transition over immutable state. The shell
    alone handles I/O and random draws, then rebinds the returned state.

Input/output:
    ``,`` reads a character; ``@`` ("Input decimal number") reads a
    whitespace-delimited token and refuses one that is not an integer.  EOF
    propagates. ``.`` emits the low byte without changing the cell.

Errors:
    ProgramError: Empty program.
    InputExhaustedError: ``,`` or ``@`` at EOF.
    ArgumentError: An ``@`` token that is not an integer.
    HaltError: Invalid stack/arithmetic operations (an empty stack read,
        zero divisor, negative shift, bad root).

Decisions:
    * Leaving the grid halts quietly.
    * Of several ``"``, the first in row-major order starts.
    * ``=`` draws from the inclusive range.
    * ``]`` shifts right by the stack top, flooring for negatives.
    * Characters outside the command table are no-ops.
    * Cells are unbounded signed integers.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from operator import add, and_, mul, or_, sub, xor
from typing import Any, NamedTuple, cast

from esolangs.exceptions import HaltError
from esolangs.languages.super_snusp.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._snapshot import named_tuple_codec
from esolangs.runtime._state import (
    WorkspaceModel,
    WorkspaceSnapshot,
    WorkspaceVariant,
)
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.memory import format_integer, parse_integer
from esolangs.runtime.randomness import Randomness, draw
from esolangs.runtime.source_hints import syntax_error, with_hint

_DIRECTIONS = ((0, 1), (1, 0), (0, -1), (-1, 0))
_RULD = (3, 2, 1, 0)
_LURD = (1, 0, 3, 2)
type _Cursor = tuple[int, int, int]
type _Tape = tuple[int, tuple[tuple[int, int], ...]]


class _State(NamedTuple):
    """The pure machine state that `_advance` maps to its successor."""

    cursor: _Cursor
    tape: _Tape
    values: tuple[int, ...]
    digit: bool  # the last command was a digit
    done: bool  # the cursor has left the grid


SNAPSHOT_CODECS = (named_tuple_codec(_State, _State._make),)


type _Effect = tuple[str, int] | None


#: The most outcomes one ``=`` may open in a branching search.  Its range is
#: the span between two runtime values rather than a fixed coin, so a single
#: command can ask for more states than any search wants to hold.  This is
#: deliberately a property of the transition rather than the caller's
#: remaining budget: that budget shrinks as the search proceeds, which would
#: make the same program decidable or not depending on when it was reached.
_EQUAL_FANOUT = 256


def _floor_root(value: int, degree: int) -> int:
    if degree <= 0 or (value < 0 and degree % 2 == 0):
        raise HaltError(
            f"';' takes the {format_integer(degree)}-th root of "
            f"{format_integer(value)}, which has no integer value: the degree "
            "must be positive, and an even root needs a non-negative value",
            hint="use positive root degrees; even degrees need nonnegative radicands",
        )
    if degree == 1 or -1 <= value <= 1:
        return value
    if degree >= abs(value).bit_length():
        # 2**degree exceeds the magnitude; an odd negative root floors to -2.
        return -2 if value < 0 else 1
    if value < 0:
        positive = _floor_root(-value, degree)
        return -positive if positive**degree == -value else -positive - 1
    low = 1
    high = 1 << ((value.bit_length() + degree - 1) // degree)
    while high - low > 1:
        middle = (low + high) // 2
        if middle**degree <= value:
            low = middle
        else:
            high = middle
    return low


def _read(cells: tuple[tuple[int, int], ...], pointer: int) -> int:
    at = bisect_left(cells, (pointer,))
    return cells[at][1] if at < len(cells) and cells[at][0] == pointer else 0


def _write(
    cells: tuple[tuple[int, int], ...], pointer: int, value: int
) -> tuple[tuple[int, int], ...]:
    at = bisect_left(cells, (pointer,))
    found = at < len(cells) and cells[at][0] == pointer
    if (found and cells[at][1] == value) or (not found and not value):
        return cells
    item = ((pointer, value),) if value else ()
    return cells[:at] + item + cells[at + found :]


def _top(values: tuple[int, ...]) -> int:
    if not values:
        raise HaltError(
            "the value stack is empty, so there is no top to read",
            hint="push a value before reading or removing the stack top",
        )
    return values[-1]


_COMBINE: dict[str, Callable[[int, int], int]] = {
    "&": and_,
    "*": mul,
    "+": add,
    "-": sub,
    "^": xor,
    "|": or_,
}


def _combine(command: str, value: int, operand: int) -> int:
    """Return the cell ``value`` combined with the stacked ``operand``."""
    if command in _COMBINE:
        return _COMBINE[command](value, operand)
    if command == ";":
        return _floor_root(value, operand)
    if command == ":":
        if not operand:
            raise HaltError(
                f"':' divides {format_integer(value)} by zero",
                hint="ensure the divisor is nonzero before dividing",
            )
        return value // operand
    if operand < 0:
        direction = "left" if command == "[" else "right"
        raise HaltError(
            f"{command!r} shifts {direction} by "
            f"{format_integer(operand)}, which is negative",
            hint="use a nonnegative shift count",
        )
    return value << operand if command == "[" else value >> operand


class _Context(NamedTuple):
    """What a per-command handler may read: the cell, stack, and shell inputs."""

    command: str
    value: int
    values: tuple[int, ...]
    pointer: int
    heading: int
    char_input: int | None
    number_input: int | None
    random_offset: int | None


class _Outcome(NamedTuple):
    """What a per-command handler changes; a ``None`` field stays as it was."""

    write: int | None = None  # new value for the current cell
    values: tuple[int, ...] | None = None
    pointer: int | None = None
    heading: int | None = None
    steps: int = 1
    effect: _Effect = None
    digit: bool = False  # the command was a digit, so the next one extends it
    done: bool = False  # halt in place instead of moving


def _skip_next(_ctx: _Context) -> _Outcome:
    return _Outcome(steps=2)


def _halt(_ctx: _Context) -> _Outcome:
    return _Outcome(done=True)


def _emit_number(ctx: _Context) -> _Outcome:
    return _Outcome(effect=("num", ctx.value))


def _pop(ctx: _Context) -> _Outcome:
    _top(ctx.values)
    return _Outcome(values=ctx.values[:-1])


def _remainder(ctx: _Context) -> _Outcome:
    divisor = _top(ctx.values)
    if not divisor:
        raise HaltError(
            "'%' takes the remainder by the stacked 0",
            hint="push a nonzero divisor before taking a remainder",
        )
    rem = abs(ctx.value) % abs(divisor)
    return _Outcome(write=-rem if ctx.value < 0 else rem)


def _arithmetic(ctx: _Context) -> _Outcome:
    return _Outcome(write=_combine(ctx.command, ctx.value, _top(ctx.values)))


def _read_char(ctx: _Context) -> _Outcome:
    if ctx.char_input is None:
        raise HaltError(
            "',' reads a character and there is no input left",
            hint="supply another input value or stop reading at end of input",
        )
    return _Outcome(write=ctx.char_input)


def _emit_char(ctx: _Context) -> _Outcome:
    return _Outcome(effect=("char", ctx.value & 0xFF))


def _reflect_ruld(ctx: _Context) -> _Outcome:
    return _Outcome(heading=_RULD[ctx.heading])


def _reflect_lurd(ctx: _Context) -> _Outcome:
    return _Outcome(heading=_LURD[ctx.heading])


def _random_between(ctx: _Context) -> _Outcome:
    other = _top(ctx.values)
    if ctx.random_offset is None:
        raise HaltError(
            "'=' needs a random draw and none was supplied",
            hint="supply a randomness source for this operation",
        )
    low, high = sorted((ctx.value, other))
    if not 0 <= ctx.random_offset <= high - low:
        raise HaltError(
            f"'=' was given the draw {format_integer(ctx.random_offset)}, outside the "
            f"0..{format_integer(high - low)} its range "
            f"{format_integer(low)}..{format_integer(high)} allows",
            hint="supply a random draw within the stated range",
        )
    return _Outcome(write=low + ctx.random_offset, values=ctx.values[:-1])


def _decrement(ctx: _Context) -> _Outcome:
    return _Outcome(write=ctx.value - 1)


def _increment(ctx: _Context) -> _Outcome:
    return _Outcome(write=ctx.value + 1)


def _move_left(ctx: _Context) -> _Outcome:
    return _Outcome(pointer=ctx.pointer - 1)


def _move_right(ctx: _Context) -> _Outcome:
    return _Outcome(pointer=ctx.pointer + 1)


def _skip_if_zero(ctx: _Context) -> _Outcome:
    return _Outcome(steps=2 if ctx.value == 0 else 1)


def _read_number(ctx: _Context) -> _Outcome:
    if ctx.number_input is None:
        raise HaltError(
            "'@' reads a number and there is no input left",
            hint="supply another input value or stop reading at end of input",
        )
    return _Outcome(write=ctx.number_input)


def _negate(ctx: _Context) -> _Outcome:
    return _Outcome(write=-ctx.value)


def _skip_if_negative(ctx: _Context) -> _Outcome:
    return _Outcome(steps=2 if ctx.value < 0 else 1)


def _push(ctx: _Context) -> _Outcome:
    return _Outcome(values=(*ctx.values, ctx.value))


def _pop_to_cell(ctx: _Context) -> _Outcome:
    return _Outcome(write=_top(ctx.values))


def _invert(ctx: _Context) -> _Outcome:
    return _Outcome(write=~ctx.value)


def _letter(ctx: _Context) -> _Outcome:
    return _Outcome(write=ord(ctx.command))


def _no_op(_ctx: _Context) -> _Outcome:
    return _Outcome()


#: Per-command handlers; digits and letters are ranges, so `_advance`
#: handles those two before consulting this table.
_HANDLERS: dict[str, Callable[[_Context], _Outcome]] = {
    "!": _skip_next,
    "'": _halt,
    "#": _emit_number,
    "$": _pop,
    "%": _remainder,
    ",": _read_char,
    ".": _emit_char,
    "/": _reflect_ruld,
    "\\": _reflect_lurd,
    "=": _random_between,
    "(": _decrement,
    ")": _increment,
    "<": _move_left,
    ">": _move_right,
    "?": _skip_if_zero,
    "@": _read_number,
    "_": _negate,
    "`": _skip_if_negative,
    "{": _push,
    "}": _pop_to_cell,
    "~": _invert,
    **dict.fromkeys("&*+-:;[]^|", _arithmetic),
}


def _advance(
    state: _State,
    code: Sequence[str],
    char_input: int | None = None,
    number_input: int | None = None,
    random_offset: int | None = None,
) -> tuple[_State, _Effect]:
    """Return the pure next state and an output effect, if this cell emits."""
    pointer, cells = state[1]
    next_state, effect, write = _tick(
        state, code, _read(cells, pointer), char_input, number_input, random_offset
    )
    if write is not None:
        next_state = next_state._replace(
            tape=(next_state.tape[0], _write(cells, pointer, write))
        )
    return next_state, effect


def _tick(
    state: _State,
    code: Sequence[str],
    value: int,
    char_input: int | None,
    number_input: int | None,
    random_offset: int | None,
) -> tuple[_State, _Effect, int | None]:
    """Compute one step and its optional write to the original pointer."""
    (row, col, heading), (pointer, cells), values, last_digit, done = state
    if done:
        return state, None, None
    command = code[row][col]
    if command in "0123456789":
        outcome = _Outcome(
            write=(10 * value if last_digit else 0) + int(command), digit=True
        )
    else:
        handler = _HANDLERS.get(command)
        if handler is None:
            is_letter = "A" <= command <= "Z" or "a" <= command <= "z"
            handler = _letter if is_letter else _no_op
        outcome = handler(
            # Skip the Python constructor wrapper.
            # [interpreter_ablations.speedup_adoption_20261103]
            tuple.__new__(
                _Context,
                (
                    command,
                    value,
                    values,
                    pointer,
                    heading,
                    char_input,
                    number_input,
                    random_offset,
                ),
            )
        )
    if outcome.done:
        return state._replace(done=True, digit=False), None, None
    if outcome.values is not None:
        values = outcome.values
    if outcome.pointer is not None:
        pointer = outcome.pointer
    if outcome.heading is not None:
        heading = outcome.heading
    d_row, d_col = _DIRECTIONS[heading]
    row += d_row * outcome.steps
    col += d_col * outcome.steps
    done = not (0 <= row < len(code) and 0 <= col < len(code[0]))
    return (
        tuple.__new__(
            _State, ((row, col, heading), (pointer, cells), values, outcome.digit, done)
        ),
        outcome.effect,
        outcome.write,
    )


_WORKSPACE_MODEL = WorkspaceModel(
    "super-snusp-v1",
    (
        "row",
        "column",
        "heading",
        "pointer",
        "cells",
        "values",
        "digit",
        "stopped",
        "input_cursor",
    ),
)


class _GridImage(NamedTuple):
    rows: tuple[str, ...]
    start: tuple[int, int]


def _prepare_grid(code: Sequence[str]) -> _GridImage:
    if not code or not (width := max(map(len, code), default=0)):
        raise syntax_error(
            "Super SNUSP program cannot be empty",
            ("provide a nonempty grid with an entry point and a terminating path"),
        )
    grid = tuple(row.ljust(width) for row in code)
    starts = [
        (r, c)
        for r, line in enumerate(grid)
        for c, char in enumerate(line)
        if char == '"'
    ]
    if not starts:
        lines = [r for r, line in enumerate(code) if line.strip()] or [0]
        starts = [(lines[-1], len(code[lines[-1]].rstrip()) - 1)]
    return _GridImage(grid, starts[0])


class _Machine:
    """Protocol shell holding one immutable Super SNUSP state value."""

    def __init__(
        self, code: Sequence[str] | _GridImage, io: IO, rng: Randomness | None = None
    ) -> None:
        image = code if isinstance(code, _GridImage) else _prepare_grid(code)
        self.code = image.rows
        self.io, self._rng = io, rng
        row, col, heading = (*image.start, 0)
        self._cells: dict[int, int] = {}
        self._digit_pointer: int | None = None
        self._digit_buf: list[str] = []
        self._core = _State((row, col, heading), (0, ()), (), digit=False, done=False)
        self._input_retry = RejectedInput()
        self._writer = _BufferedOutput()

    def _flush_digits(self) -> None:
        if self._digit_buf:
            assert self._digit_pointer is not None
            value = parse_integer("".join(self._digit_buf))
            if value:
                self._cells[self._digit_pointer] = value
            else:
                self._cells.pop(self._digit_pointer, None)
            self._digit_buf.clear()
            self._digit_pointer = None

    @property
    def state(self) -> _State:
        self._flush_digits()
        return self._core._replace(
            tape=(self._core.tape[0], tuple(sorted(self._cells.items())))
        )

    @state.setter
    def state(self, state: _State) -> None:
        self._digit_buf.clear()
        self._digit_pointer = None
        pointer, cells = state.tape
        self._cells = dict(cells)
        self._core = state._replace(tape=(pointer, ()))

    @property
    def halted(self) -> bool:
        return self._core.done

    #: ``ip`` is a cell of the program's own rectangle: the first two
    #: parts are a row and a column, and the rest is a heading.  Without
    #: this a caller cannot tell the pair from a call depth or a frame
    #: stack, which look identical and mean somewhere else entirely.
    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...] | None:
        return None if self.halted else self._core.cursor

    @property
    def memory(self) -> list[int]:
        return [value for _, value in self.state.tape[1]]

    @property
    def stack(self) -> list[object]:
        return list(self._core.values)

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        self._flush_digits()
        cursor = self._input_retry.cursor(self.io.progress())
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            row=self._core.cursor[0],
            column=self._core.cursor[1],
            heading=self._core.cursor[2],
            pointer=self._core.tape[0],
            cells=frozenset(self._cells.items()),
            values=tuple(self._core.values),
            digit=self._core.digit,
            stopped=self._core.done,
            input_cursor=(
                cursor
                if accepted is None
                else WorkspaceVariant("pending_output", (cursor, accepted))
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        self._flush_digits()
        state = self.state
        pointer, cells = state.tape
        boundary = (
            *state.cursor,
            pointer,
            cells,
            state.values,
            state.digit,
            state.done,
            self.io.progress(),
        )
        snapshot = self._input_retry.snapshot(boundary)
        return self._writer.snapshot(snapshot)

    # The all-random-outcomes search.  ``_State`` is already the whole
    # machine -- ``done`` included -- so the branching state is that value
    # unchanged, minus the input cursor ``snapshot`` adds: input is declined
    # below rather than forked, and output cannot affect a later command.

    def branching_snapshot(self) -> _State:
        """Acquire a branch root or replay the fault of an already rejected read."""
        self._input_retry.raise_if_rejected()
        return self.state

    def branching_halted(self, state: object) -> bool:
        """Report whether ``state`` has left the grid."""
        return cast(_State, state).done

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_State, ...] | None:
        """Return the state for every value ``=`` could store.

        Mirrors :meth:`step`'s draw *condition*: an ``=`` with nothing on the
        stack draws nothing and raises inside the transition, so it is left
        to the single deterministic call rather than forked over an empty
        range.

        The range is the inclusive span between the current cell and the
        stack top, unbounded in principle (unlike a coin or a heading), so
        it is charged against ``limit`` here rather than materialized first.

        A :class:`~esolangs.exceptions.HaltError` from the transition
        propagates, as out of :meth:`step`: it means the program halted on an
        invalid operation, and catching it would hide a *terminating* branch
        and let the search report a universal hang for a program that stops.
        """
        if limit < 1:
            return None
        current = cast(_State, state)
        row, col, _ = current.cursor
        pointer, cells = current.tape
        values = current.values
        command = self.code[row][col]
        if command in ",@":
            return None

        offsets: tuple[int | None, ...] = (None,)
        if command == "=" and values:
            low, high = sorted((_read(cells, pointer), values[-1]))
            outcomes = high - low + 1
            if outcomes > _EQUAL_FANOUT:
                raise with_hint(
                    TimeoutError(
                        f"undecided: one '=' spanning {format_integer(outcomes)} "
                        f"values exceeds the {_EQUAL_FANOUT}-outcome cap "
                        "on a single transition"
                    ),
                    (
                        f"keep the random range within {_EQUAL_FANOUT} values; "
                        "limit does not raise this transition cap"
                    ),
                )
            if outcomes > limit:
                return None
            offsets = tuple(range(outcomes))

        return tuple(
            _advance(current, self.code, None, None, offset)[0] for offset in offsets
        )

    def step(self) -> None:
        if self.halted:
            return
        (row, col, heading), (pointer, _) = self._core.cursor, self._core.tape
        command = self.code[row][col]
        if "0" <= command <= "9":
            if self._core.digit:
                if not self._digit_buf:
                    self._digit_pointer = pointer
                    prev = self._cells.get(pointer, 0)
                    if prev:
                        self._digit_buf.append(str(prev))
            else:
                self._flush_digits()
                self._digit_pointer = pointer
            self._digit_buf.append(command)
            d_row, d_col = _DIRECTIONS[heading]
            row += d_row
            col += d_col
            done = not (0 <= row < len(self.code) and 0 <= col < len(self.code[0]))
            self._core = tuple.__new__(
                _State,
                ((row, col, heading), (pointer, ()), self._core.values, True, done),
            )
            return
        self._flush_digits()
        cell = self._cells.get(pointer, 0)
        values = self._core.values
        command = self.code[row][col]
        char_input = self.io.input_char() if command == "," else None
        number_input = (
            self._input_retry.read(self.io, self.io.input_num)
            if command == "@"
            else None
        )
        random_offset = None
        if command == "=" and values:
            low, high = sorted((cell, values[-1]))
            random_offset = draw(self._rng, high - low + 1)
        state, effect, write = _tick(
            self._core, self.code, cell, char_input, number_input, random_offset
        )
        if effect is not None:
            kind, value = effect
            io = self.io
            if isinstance(io, ScriptedIO):
                if kind == "char":
                    char = chr(value)
                    self._writer.write(io, char, first=partial(io.print_char, char))
                else:
                    self._writer.write(
                        io, format_integer(value), first=partial(io.print_num, value)
                    )
            else:
                self._core = state
                if kind == "char":
                    io.print_char(chr(value))
                else:
                    io.print_num(value)
        if write is not None:
            if write:
                self._cells[pointer] = write
            else:
                self._cells.pop(pointer, None)
        self._core = state


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the prepared grid and bind invocation-owned randomness."""
    if not isinstance(source, list):
        raise TypeError("super_snusp machines require split text source")
    if options.keys() - {"rng"}:
        raise TypeError("super_snusp machines accept only the rng runtime option")
    image = _prepare_grid(source)
    return RandomRuntimePlan.driven(
        partial(_Machine, image), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: list[str], io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Execute a Super SNUSP grid."""
    machine = _Machine(code, io, rng)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO, rng: Randomness | None = None) -> None:
    """Execute a Super SNUSP grid."""
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run, shape="strip")
