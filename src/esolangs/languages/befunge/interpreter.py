r"""Befunge-93: the program is a grid, and a pointer walks it.

Syntax:
    0-9      push a digit
    + - * / %  pop ``a``, then ``b``, and push ``b op a``
    !        push ``not a``
    `        push ``b > a``
    :        duplicate the top
    \        swap the top two
    $        drop one
    > v < ^  set the heading
    ?        pick a heading at random
    _        pop; head right on zero, else left
    |        pop; head down on zero, else up
    #        jump over the next cell
    "        toggle string mode, which pushes every cell it crosses as a byte
    g        pop ``y``, ``x`` and push that cell
    p        pop ``y``, ``x``, ``v`` and write ``v`` there, so a program can
             rewrite itself
    .        print a number and a space
    ,        print a character
    &        read a number
    ~        read a character
    @        halt
    other    nothing

Execution:
    The pointer starts at the top left, heading right, and carries one
    stack. It wraps at the edges of the 80x25 grid and executes each
    cell it lands on.

Input/output:
    ``&`` reads a number and ``~`` a character; EOF on either propagates.

Errors:
    ProgramError: an empty program; one wider than 80 columns or taller than
    25 rows (spaces past column 80 are dropped, not counted); a source cell
    that is no ASCII character.
    InputExhaustedError: ``&`` or ``~`` at EOF.
    ArgumentError: an ``&`` token that is not an integer.
    HaltError: a zero divisor with no input left to read the result from; a
    value outside 32-bit signed.

Decisions:
    * Where the spec is silent this follows the C reference interpreter,
      unless a Decision below says otherwise.
    * Division rounds down, as the wiki says ("rounded down"): -7 / 2 is
      -4, and ``%`` pairs with it, so -7 % 2 is 1.
    * A zero divisor reads the result from the user.
    * A pop off the empty stack yields 0, ``g`` outside the grid pushes 0,
      ``p`` outside is ignored.
    * Values are 32-bit signed, the wiki's "32-bit elements"; past that
      aborts.  The reference's C long varies by host.  Source cells are
      ASCII, 0 to 127, control characters and DEL included: the page's
      playfield is "a rectangular grid of ASCII characters", so a source
      character above 127 is refused (2026-12-31; until then bytes to 255
      were accepted, and the generator wrote cells at 128 to 255).  Only
      LF and CR cannot be cells: they end rows, by the one line-ending rule
      of docs/limitations.md.
      ``p`` stores its value mod 256, as the reference's byte array does:
      the page's "character with ASCII value v" fixes no value past 127.
      The page's Befunge-97 pseudo-quine holds curly quotes (U+2018 and
      U+2019 around ``88``), paste damage whose one repair is the ASCII
      ``'`` they stand for; that program is outside Befunge-93 either way.
    * Spaces past column 80 are no content: the wiki's FizzBuzz and short 99
      Bottles carry such padding.  Other content past 80x25 is refused, not
      truncated.
    * Every character outside the table, space included, does nothing.
    * ``,`` prints its value mod 256 as a byte.
    * EOF on ``&`` or ``~`` raises rather than pushing -1 (the wiki's cats
      test for -1, so they end with the error); a zero divisor with no input
      left halts.  ``&`` takes only a decimal integer token.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from functools import partial
from typing import Any, NamedTuple, cast

from esolangs.exceptions import HaltError
from esolangs.languages.befunge.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._input_retry import RejectedInput
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._snapshot import named_tuple_codec
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, ScriptedIO, _BufferedOutput
from esolangs.runtime.randomness import Randomness, draw
from esolangs.runtime.source_hints import syntax_error

#: ``?`` picks one, in the order the shell's draw maps to: right, down, left, up.
_DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
_HEADINGS = dict(zip(">v<^", _DIRECTIONS, strict=True))
#: ``_`` and ``|``: the heading on a popped zero, and on anything else.
_BRANCHES = {"_": ((1, 0), (-1, 0)), "|": ((0, 1), (0, -1))}
#: Commands that read from outside the state; a zero divisor reads too.
_READS = {"~": "char", "&": "number", "?": "draw"}
#: Commands that only touch the stack: how many they pop (top first), and
#: what they push in its place.
_STACK_OPS: dict[str, tuple[int, Callable[..., tuple[int, ...]]]] = {
    **{digit: (0, lambda d=int(digit): (d,)) for digit in "0123456789"},
    "+": (2, lambda a, b: (b + a,)),
    "-": (2, lambda a, b: (b - a,)),
    "*": (2, lambda a, b: (b * a,)),
    "!": (1, lambda a: (int(not a),)),
    "`": (2, lambda a, b: (int(b > a),)),
    ":": (1, lambda a: (a, a)),
    "\\": (2, lambda a, b: (a, b)),
    "$": (1, lambda _a: ()),
}
_WIDTH = 80
_HEIGHT = 25
#: The wiki's "32-bit elements"; the reference's C long was host-sized
#: (64 bits on macOS and Linux, 32 on Windows), so a host width split runs.
_VALUE_BITS = 32
_MIN_VALUE = -(1 << (_VALUE_BITS - 1))
_MAX_VALUE = (1 << (_VALUE_BITS - 1)) - 1
type _Cursor = tuple[int, int, int, int]
type _Grid = tuple[tuple[str, ...], ...]
#: Persistent cons cells keep push/pop O(1) without changing old states.
type _Stack = tuple[int, _Stack] | None


class _State(NamedTuple):
    cursor: _Cursor
    grid: _Grid
    stack: _Stack
    string: bool
    done: bool


SNAPSHOT_CODECS = (named_tuple_codec(_State, _State._make),)


type _Effect = str | None


def _pop(stack: _Stack) -> tuple[int, _Stack]:
    """Return the top and the rest; an empty stack reads as 0."""
    return (0, None) if stack is None else stack


def _pops(stack: _Stack, count: int) -> tuple[tuple[int, ...], _Stack]:
    """Return the top ``count`` values, top first, and the rest."""
    values = []
    for _ in range(count):
        value, stack = (0, None) if stack is None else stack
        values.append(value)
    return tuple(values), stack


def _push(stack: _Stack, *values: int) -> _Stack:
    """Return a stack with the values pushed in order."""
    if any(value < _MIN_VALUE or value > _MAX_VALUE for value in values):
        raise HaltError("Befunge integer exceeds the 32-bit range")
    for value in values:
        stack = (value, stack)
    return stack


def _divide(a: int, b: int, command: str, number_input: int | None) -> int:
    """Return ``b / a`` or ``b % a``, with the quotient rounded down.

    On a zero divisor the result is read from the user instead; with no
    input left that raises :class:`HaltError`.
    """
    if not a:
        if number_input is None:
            raise HaltError(
                f"'{command}' divides by zero and needs a result",
                hint="ensure the divisor is nonzero before dividing",
            )
        return number_input
    return b // a if command == "/" else b % a


def _values(stack: _Stack) -> tuple[int, ...]:
    """Return the stack in bottom-to-top order without recursive traversal."""
    values = []
    while stack is not None:
        value, stack = stack
        values.append(value)
    return tuple(reversed(values))


def _supplied(value: int | None, command: str, what: str) -> int:
    """Return an input the shell read for ``command``; refuse a missing one."""
    if value is None:
        raise HaltError(
            f"'{command}' reads {what} and there is no input left",
            hint="supply another input value or stop reading at end of input",
        )
    return value


def _put(grid: _Grid, x: int, y: int, value: int) -> _Grid:
    """Return the grid with cell (x, y) set to a byte; outside, unchanged."""
    if not (0 <= y < len(grid) and 0 <= x < len(grid[0])):
        return grid
    row = (*grid[y][:x], chr(value & 0xFF), *grid[y][x + 1 :])
    return (*grid[:y], row, *grid[y + 1 :])


def _reads(state: _State) -> str | None:
    """Name what the next command takes from outside the state, if anything.

    ``"char"`` for ``~``, ``"number"`` for ``&``, ``"divisor"`` for a zero
    divisor (an empty stack pops as 0, so ``/`` alone reads too), and
    ``"draw"`` for ``?``.  String mode reads nothing: it pushes the cell.
    """
    (col, row, _dx, _dy), grid, stack, string, done = state
    if done or string:
        return None
    command = grid[row][col]
    if command in "/%" and _pop(stack)[0] == 0:
        return "divisor"
    return _READS.get(command)


def _advance(
    state: _State,
    char_input: int | None = None,
    number_input: int | None = None,
    random_dir: int | None = None,
) -> tuple[_State, _Effect]:
    """Run the cell under the pointer, then move one cell along the heading.

    Inputs come from the shell, which reads what :func:`_reads` names; the
    result is the next state and the text this cell prints, if any.
    """
    (col, row, dx, dy), grid, stack, string, done = state
    if done:
        return state, None
    command, effect = grid[row][col], None
    if string and command != '"':
        stack = _push(stack, ord(command))
    elif command in _STACK_OPS:
        arity, operation = _STACK_OPS[command]
        popped, stack = _pops(stack, arity)
        stack = _push(stack, *operation(*popped))
    else:
        match command:
            case '"':
                string = not string
            case ">" | "v" | "<" | "^":
                dx, dy = _HEADINGS[command]
            case "?":
                if random_dir is None:
                    raise HaltError(
                        "'?' needs a random draw and none was supplied",
                        hint="supply a randomness source for this operation",
                    )
                dx, dy = _DIRECTIONS[random_dir]
            case "_" | "|":
                a, stack = _pop(stack)
                dx, dy = _BRANCHES[command][bool(a)]
            case "#":
                col, row = (col + dx) % len(grid[0]), (row + dy) % len(grid)
            case "/" | "%":
                (a, b), stack = _pops(stack, 2)
                stack = _push(stack, _divide(a, b, command, number_input))
            case ".":
                a, stack = _pop(stack)
                effect = f"{a} "
            case ",":
                a, stack = _pop(stack)
                effect = chr(a & 0xFF)
            case "g":
                (y, x), stack = _pops(stack, 2)
                in_grid = 0 <= y < len(grid) and 0 <= x < len(grid[0])
                stack = _push(stack, ord(grid[y][x]) if in_grid else 0)
            case "p":
                (y, x, value), stack = _pops(stack, 3)
                grid = _put(grid, x, y, value)
            case "&":
                stack = _push(stack, _supplied(number_input, "&", "a number"))
            case "~":
                stack = _push(stack, _supplied(char_input, "~", "a character"))
            case "@":
                done = True
    col, row = (col + dx) % len(grid[0]), (row + dy) % len(grid)
    # Skip the Python constructor wrapper.
    # [interpreter_ablations.speedup_adoption_20261103]
    return tuple.__new__(
        _State, ((col, row, dx, dy), grid, stack, string, done)
    ), effect


_WORKSPACE_MODEL = WorkspaceModel(
    "befunge-v1",
    ("x", "y", "dx", "dy", "grid", "stack", "string", "stopped", "input_cursor"),
)


class _Program(NamedTuple):
    """The validated, padded torus before any self-modification."""

    grid: _Grid


def _parse_grid(code: Sequence[str]) -> _Program:
    """Validate source once and retain the immutable 80-by-25 playfield."""
    # Spaces past column 80 are no content: the torus is 80 wide either
    # way.  The wiki's FizzBuzz and short 99 Bottles carry such padding.
    code = [row[:_WIDTH] if not row[_WIDTH:].strip(" ") else row for row in code]
    if not code or not (width := max(map(len, code), default=0)):
        raise syntax_error(
            "Befunge program cannot be empty",
            "provide a nonempty grid; @ halts immediately",
        )
    if width > _WIDTH or len(code) > _HEIGHT:
        raise syntax_error(
            "Befunge program exceeds its 80x25 playfield",
            "keep each row at most 80 characters and the grid at most 25 rows",
        )
    if any(ord(char) > 0x7F for row in code for char in row):
        raise ValueError("Befunge source cells must be ASCII")
    rows = [row.ljust(_WIDTH) for row in code]
    rows.extend(" " * _WIDTH for _ in range(_HEIGHT - len(rows)))
    return _Program(tuple(tuple(row) for row in rows))


class _Machine:
    """Protocol shell holding one immutable Befunge state value."""

    #: The first draw is a fact about the program, so a seed makes it repeat.

    def __init__(
        self, code: Sequence[str] | _Program, io: IO, rng: Randomness | None = None
    ) -> None:
        program = code if isinstance(code, _Program) else _parse_grid(code)
        self.grid = program.grid
        self.io, self._rng = io, rng
        self._rejected_input = RejectedInput()
        self._writer = _BufferedOutput()
        self.state = _State((0, 0, 1, 0), self.grid, None, string=False, done=False)

    @property
    def halted(self) -> bool:
        return self.state.done

    #: ``ip`` is a cell of the program's own rectangle: a column and a row,
    #: then the heading, so a caller can draw it rather than guess.
    ip_shape = "grid"

    @property
    def ip(self) -> tuple[int, ...] | None:
        col, row, dx, dy = self.state.cursor
        return None if self.halted else (row, col, dx, dy)

    @property
    def stack(self) -> list[object]:
        return list(_values(self.state.stack))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        stack = []
        rest = self.state.stack
        while rest is not None:
            value, rest = rest
            stack.append(value)
        cursor = self._rejected_input.cursor(self.io.progress())
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            x=self.state.cursor[0],
            y=self.state.cursor[1],
            dx=self.state.cursor[2],
            dy=self.state.cursor[3],
            grid=tuple(tuple(row) for row in self.state.grid),
            stack=tuple(reversed(stack)),
            string=self.state.string,
            stopped=self.state.done,
            input_cursor=(
                cursor
                if accepted is None
                else WorkspaceVariant("pending_output", (cursor, accepted))
            ),
        )

    def snapshot(self) -> tuple[object, ...]:
        cursor, grid, stack, string, done = self.state
        boundary = self._rejected_input.snapshot(
            (*cursor, grid, _values(stack), string, done, self.io.progress())
        )
        return self._writer.snapshot(boundary)

    def branching_snapshot(self) -> _State:
        """Acquire a branch root or replay the fault of an already rejected read."""
        self._rejected_input.raise_if_rejected()
        return self.state

    def branching_halted(self, state: object) -> bool:
        """Report whether ``state`` has reached ``@``."""
        return cast(_State, state).done

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_State, ...] | None:
        """Return one state per direction ``?`` could take.

        ``None`` for an input cell, whose read cannot be forked.  A
        transition that raises is left to propagate, as it does from
        :meth:`step`: catching it would hide a halting branch.
        """
        if limit < 1:
            return None
        current = cast(_State, state)
        if current.done:
            return (current,)
        match _reads(current):
            case None:
                return (_advance(current)[0],)
            case "draw":
                if limit < 4:
                    return None
                return tuple(_advance(current, random_dir=d)[0] for d in range(4))
            case _:
                return None  # a read cannot be forked

    def step(self) -> None:
        if self.halted:
            return
        reads = _reads(self.state)
        char_input = self.io.input_char() if reads == "char" else None
        number_input = None
        if reads in ("number", "divisor"):
            try:
                number_input = self._rejected_input.read(self.io, self.io.input_num)
            except EOFError:
                # `&` is a plain read: its EOF propagates.  A zero divisor
                # gets no result instead, and halts as documented.
                if reads == "number":
                    raise
        random_dir = draw(self._rng, 4) if reads == "draw" else None
        try:
            state, effect = _advance(self.state, char_input, number_input, random_dir)
        except HaltError as error:
            if number_input is not None:
                self._rejected_input.remember(error)
            raise
        io = self.io
        if effect is not None and isinstance(io, ScriptedIO):
            self._writer.write(io, effect)
            effect = None
        self.state = state
        if effect is not None:
            io.print_str(effect)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the parsed torus and bind an invocation-owned random source."""
    if not isinstance(source, list):
        raise TypeError("befunge machines require split text source")
    if options.keys() - {"rng"}:
        raise TypeError("befunge machines accept only the rng runtime option")
    program = _parse_grid(source)
    return RandomRuntimePlan.driven(
        partial(_Machine, program), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: list[str], io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Execute a Befunge grid."""
    machine = _Machine(code, io, rng)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO, rng: Randomness | None = None) -> None:
    """Execute a Befunge grid."""
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run, shape="strip")
