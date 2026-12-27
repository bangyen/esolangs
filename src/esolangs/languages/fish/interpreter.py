r"""Fish (``><>``): a fish swims a codebox, with a stack of stacks.

The fish starts top left swimming right and wraps at the edges of the box.
Each cell it swims through is a command.  This is the current non-threaded
language.  Cells hold raw Unicode codepoints.  ``p`` may grow the box's
positive bounds and use negative coordinates as storage.  Division is
Python's true division, matching the spec's floating result.

Syntax:
    ``> < ^ v``: set the heading.
    ``/ \ | _ #``: mirrors the fish bounces off.
    ``x``: turns at random.
    ``!``: skips the next cell.
    ``?``: pops and skips the next cell on zero.
    ``.``: pops ``y``, ``x`` and jumps there.
    ``0``-``9``, ``a``-``f``: push a hex digit.
    ``+ - * , %``: pop ``a``, then ``b``, and push ``b op a`` (``,`` divides).
    ``= ( )``: push ``b == a``, ``b < a``, ``b > a`` as 1 or 0.
    ``'`` or ``"``: start string mode, pushing each cell's codepoint until
    a closing quote ends it.
    ``:``: duplicates.
    ``~``: drops.
    ``$``: swaps the top two.
    ``@``: moves the top under the next two.
    ``}`` and ``{``: rotate the whole stack right and left.
    ``r``: reverses the stack.
    ``l``: pushes the stack's length.
    ``[``: pops ``n`` and moves the top ``n`` values onto a new stack.
    ``]``: pours the current stack back into the one below (or empties the
    last).
    ``&``: moves the top into the stack's register, or the register back.
    ``g``: pops ``y``, ``x`` and pushes that cell.
    ``p``: pops ``y``, ``x``, ``v`` and writes ``v`` there.
    ``i``: reads a character (-1 at EOF).
    ``o``: prints a character.
    ``n``: prints a number.
    ``;``: halts.
    space: does nothing.

Input/output:
    ``i`` pushes -1 at EOF and the run goes on.

Errors:
    ProgramError: An empty program.
    HaltError: Invalid instructions, stack underflow, and division by zero.

Decisions:
    * An IP that ``.`` sends past the box re-enters it modulo the box's size;
      the spec leaves this open, and fish.py instead walks the empty cells to
      the edge.  A negative target does too: the wiki's calculator jumps to
      column -1 to land on column 0, which fish.py refuses.
    * A string pushes an empty cell (past a short row) as 0, its ``g`` value;
      fish.py pushes a space, as it stores spaces as 0.
    * A count, coordinate, ``p`` value or ``o`` codepoint that is not a whole
      number is an error.  Only a space and an empty cell are no-ops: a tab,
      or a control character ``p`` writes, is invalid.
    * A string ends only at the quote that opened it.
    * ``%`` is floored (Python's, as fish.py): ``-1 3 %`` is 2.
    * ``n`` prints a whole-valued float as an integer and any other float in
      Python's shortest form.
    * No stack pre-population (fish.py's ``--value``): input comes by ``i``.
    * An empty program is refused: the codebox has no cell to start on.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from types import MappingProxyType
from typing import Any, NamedTuple, Never, cast

from esolangs.exceptions import HaltError
from esolangs.languages.fish.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._linked_stack import Stack, from_values, values
from esolangs.runtime._machine import RandomRuntimePlan, RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot, WorkspaceVariant
from esolangs.runtime.io import IO, _BufferedOutput
from esolangs.runtime.memory import format_integer
from esolangs.runtime.randomness import Randomness, draw
from esolangs.runtime.source_hints import syntax_error

type Number = int | float
#: The immutable semantic state: x, y, dx, dy, the codebox mapping, the stack
#: scopes, the registers, the quote mode, the halt flag, and the box bounds.
type _Run[S, R] = tuple[
    int,
    int,
    int,
    int,
    Mapping[tuple[int, int], int],
    S,
    R,
    str | None,
    bool,
    int,
    int,
]
type _Core = _Run[tuple[tuple[Number, ...], ...], tuple[Number | None, ...]]
#: A live scope: its stack, register, and stack length, kept so ``l`` is
#: O(1) (counting the list made a loop of ``l`` quadratic: 100k steps 160 s).
type _Scope = tuple[Stack[Number], Number | None, int]
type _Live = _Run[_Scope, Stack[_Scope]]
type _Write = tuple[tuple[int, int], int]
#: The hashable snapshot: a core with its codebox flattened and the input
#: cursor appended, which is what the cycle detector stores.
type _State = tuple[object, ...]
#: ``(kind, value)``: ``"char"`` is a codepoint to print, ``"num"`` its text.
type _Effect = tuple[str, object] | None

_DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))
_NOP = " \0"


def _integer(value: Number) -> int:
    """Return an integer operand or fail as Fish does on invalid use."""
    if isinstance(value, float) and not value.is_integer():
        raise HaltError("something smells fishy...", hint="use a whole-number operand")
    return int(value)


def _character(value: Number) -> str:
    """Decode a codepoint or raise a Fish runtime error."""
    value = _integer(value)
    if not 0 <= value <= 0x10FFFF:
        raise HaltError("something smells fishy...")
    return chr(value)


def _nonzero(value: Number) -> Number:
    """Return a nonzero operand or fail as Fish does on a zero divisor."""
    if value == 0:
        raise HaltError("something smells fishy...", hint="use a nonzero divisor")
    return value


#: Dyadic operators by command character.
_OPERATORS: dict[str, Callable[[Number, Number], Number]] = {
    "+": lambda left, right: left + right,
    "-": lambda left, right: left - right,
    "*": lambda left, right: left * right,
    ",": lambda left, right: left / _nonzero(right),
    "%": lambda left, right: left % _nonzero(right),
    "(": lambda left, right: int(left < right),
    ")": lambda left, right: int(left > right),
    "=": lambda left, right: int(left == right),
}


def _calculate(command: str, left: Number, right: Number) -> Number:
    """Evaluate arithmetic, rejecting unsupported floating results."""
    try:
        result = _OPERATORS[command](left, right)
    except OverflowError:
        raise HaltError("something smells fishy...") from None
    if isinstance(result, float) and not math.isfinite(result):
        raise HaltError("something smells fishy...")
    return result


def _fail(hint: str = "check the operand bounds for this instruction") -> Never:
    raise HaltError("something smells fishy...", hint=hint)


def _pop(
    stack: Stack[Number], hint: str = "push a value before removing the stack top"
) -> tuple[Number, Stack[Number]]:
    if stack is None:
        _fail(hint)
    return stack


def _random_direction(choice: int | None) -> tuple[int, int]:
    if choice is None:
        _fail("supply a randomness source for this operation")
    return _DIRECTIONS[choice]


def _moved(
    x: int, y: int, dx: int, dy: int, width: int, height: int
) -> tuple[int, int]:
    """Return the cell one step along ``(dx, dy)``, wrapping the box."""
    return (x + dx) % width, (y + dy) % height


def _written(
    cells: Mapping[tuple[int, int], int], key: tuple[int, int], value: int
) -> Mapping[tuple[int, int], int]:
    """Return ``cells`` with ``key`` set to ``value``, as a fresh mapping."""
    updated = dict(cells)
    updated[key] = value
    return MappingProxyType(updated)


def _output(command: str, value: Number) -> _Effect:
    """Return the effect of ``o`` (a character) or ``n`` (a number's text)."""
    if command == "o":
        return "char", _character(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            _fail()
        if value.is_integer():
            value = int(value)
    return "num", format_integer(value) if isinstance(value, int) else str(value)


def _coordinates(stack: Stack[Number]) -> tuple[int, int, Stack[Number]]:
    """Pop y before x, validating each coordinate in input order."""
    y, stack = _pop(stack)
    iy = _integer(y)
    x, stack = _pop(stack)
    return _integer(x), iy, stack


def _rotated(stack: list[Number], shift: int) -> list[Number]:
    """Rotate the stack: ``shift`` -1 moves the top to the bottom, 1 back."""
    if not stack:
        _fail("push a value before rotating the stack")
    return stack[shift:] + stack[:shift]


#: Commands that only touch the stack top: how many they pop (top first), and
#: what they push in its place.
_STACK_OPS: dict[str, tuple[int, Callable[..., tuple[Number, ...]]]] = {
    **{digit: (0, lambda d=int(digit, 16): (d,)) for digit in "0123456789abcdef"},
    **{op: (2, lambda a, b, op=op: (_calculate(op, b, a),)) for op in _OPERATORS},
    ":": (1, lambda a: (a, a)),
    "~": (1, lambda _a: ()),
    "$": (2, lambda a, b: (a, b)),
    "@": (3, lambda a, b, c: (a, c, b)),
}


def _stack_op(command: str, stack: Stack[Number]) -> tuple[Stack[Number], int]:
    """Apply a top-only command; return the stack and its length change."""
    arity, operation = _STACK_OPS[command]
    popped = []
    for _ in range(arity):
        value, stack = _pop(stack)
        popped.append(value)
    pushed = operation(*popped)
    return from_values(pushed, stack), len(pushed) - arity


#: Commands that rearrange the whole stack.
_SHUFFLES: dict[str, Callable[[list[Number]], list[Number]]] = {
    "}": lambda stack: _rotated(stack, -1),
    "{": lambda stack: _rotated(stack, 1),
    "r": lambda stack: stack[::-1],
}
#: Arrows set the heading; mirrors reflect it.
_TURNS: dict[str, Callable[[int, int], tuple[int, int]]] = {
    ">": lambda _dx, _dy: (1, 0),
    "<": lambda _dx, _dy: (-1, 0),
    "^": lambda _dx, _dy: (0, -1),
    "v": lambda _dx, _dy: (0, 1),
    "/": lambda dx, dy: (-dy, -dx),
    "\\": lambda dx, dy: (dy, dx),
    "|": lambda dx, dy: (-dx, dy),
    "_": lambda dx, dy: (dx, -dy),
    "#": lambda dx, dy: (-dx, -dy),
}


def _scope(
    command: str,
    stack: Stack[Number],
    held: Number | None,
    size: int,
    parents: Stack[_Scope],
) -> tuple[Stack[Number], Number | None, int, Stack[_Scope]]:
    if command == "[":
        value, stack = _pop(stack)
        count = _integer(value)
        moved = []
        if count < 0:
            _fail("use a stack split count from 0 to the current stack length")
        for _ in range(count):
            value, stack = _pop(
                stack, "use a stack split count from 0 to the current stack length"
            )
            moved.append(value)
        saved = (stack, held, size - 1 - count)
        return from_values(reversed(moved)), None, count, (saved, parents)
    if command == "]":
        if parents is None:
            return None, None, 0, None
        (outer, register, below), parents = parents
        return from_values(values(stack), outer), register, size + below, parents
    if held is None:
        held, stack = _pop(stack)
        return stack, held, size - 1, parents
    return (held, stack), None, size + 1, parents


def _linked(core: _Core) -> _Live:
    stacks, registers = core[5:7]
    parents = from_values(
        (from_values(stack), held, len(stack))
        for stack, held in zip(stacks[:-1], registers[:-1], strict=True)
    )
    top = (from_values(stacks[-1]), registers[-1], len(stacks[-1]))
    return (*core[:5], top, parents, *core[7:])


def _flat(core: _Live) -> _Core:
    scopes = (*values(core[6]), core[5])
    stacks = tuple(values(stack) for stack, _, _ in scopes)
    registers = tuple(held for _, held, _ in scopes)
    return (*core[:5], stacks, registers, *core[7:])


# :func:`_advance` is the pure transition over an immutable :data:`_Core`; the
# ``i`` value arrives already read, and ``x``'s direction already drawn.
# :meth:`_Machine.step` is the shell that reads, draws, and writes the effect.
def _advance(
    state: _Core,
    char_input: int | None = None,
    random_dir: int | None = None,
) -> tuple[_Core, _Effect]:
    if state[8]:
        return state, None
    command = _character(state[4].get((state[0], state[1]), 0))
    moved, effect, write = _tick(_linked(state), command, char_input, random_dir)
    if write is not None:
        moved = (*moved[:4], _written(moved[4], *write), *moved[5:])
    return _flat(moved), effect


def _tick(
    state: _Live, command: str, char_input: int | None, random_dir: int | None
) -> tuple[_Live, _Effect, _Write | None]:
    """Return the next core and any output effect for the cell at the IP.

    Pure.  ``char_input`` is what ``i`` pushes (``None`` is EOF, so -1);
    ``random_dir`` is the draw ``x`` selects from.  The shell supplies both.
    """
    x, y, dx, dy, cells, (stack, held, size), parents, quote, halted, width, height = (
        state
    )
    write = None
    effect: _Effect = None
    if quote is not None:
        if command == quote:
            quote = None
        else:
            stack, size = (ord(command), stack), size + 1
    elif command in _STACK_OPS:
        stack, change = _stack_op(command, stack)
        size += change
    elif command == "l":
        stack, size = (size, stack), size + 1
    elif command in _SHUFFLES:
        stack = from_values(_SHUFFLES[command](list(values(stack))))
    elif command in _TURNS:
        dx, dy = _TURNS[command](dx, dy)
    else:
        match command:
            case "'" | '"':
                quote = command
            case "x":
                dx, dy = _random_direction(random_dir)
            case "!":
                x, y = _moved(x, y, dx, dy, width, height)
            case "?":
                test, stack = _pop(stack)
                size -= 1
                if test == 0:
                    x, y = _moved(x, y, dx, dy, width, height)
            case ".":
                x, y, stack = _coordinates(stack)
                size -= 2
            case "[" | "]" | "&":
                stack, held, size, parents = _scope(command, stack, held, size, parents)
            case "g":
                px, py, stack = _coordinates(stack)
                stack, size = (cells.get((px, py), 0), stack), size - 1
            case "p":
                px, py, stack = _coordinates(stack)
                value, stack = _pop(stack)
                size -= 3
                write = (px, py), _integer(value)
                width, height = max(width, px + 1), max(height, py + 1)
            case "i":
                stack = (-1 if char_input is None else char_input), stack
                size += 1
            case "o" | "n":
                value, stack = _pop(stack)
                size -= 1
                effect = _output(command, value)
            case ";":
                return (*state[:8], True, width, height), None, None
            case _ if command not in _NOP:
                _fail("use an instruction documented by esolangs describe --spec Fish")
    x, y = _moved(x, y, dx, dy, width, height)
    return (
        (
            x,
            y,
            dx,
            dy,
            cells,
            (stack, held, size),
            parents,
            quote,
            halted,
            width,
            height,
        ),
        effect,
        write,
    )


def _freeze(core: _Core, progress: int) -> _State:
    """Return ``core`` as the hashable snapshot the cycle detector stores."""
    x, y, dx, dy, cells, stacks, registers, quote, halted, width, height = core
    return (
        x,
        y,
        dx,
        dy,
        tuple(sorted(cells.items())),
        stacks,
        registers,
        quote,
        halted,
        width,
        height,
        progress,
    )


def _thaw(state: _State) -> tuple[_Core, int]:
    """Invert :func:`_freeze` for a branching successor."""
    (x, y, dx, dy, cells, stacks, registers, quote, halted, width, height, progress) = (
        state
    )
    return (
        (
            cast(int, x),
            cast(int, y),
            cast(int, dx),
            cast(int, dy),
            MappingProxyType(
                dict(cast(tuple[tuple[tuple[int, int], int], ...], cells))
            ),
            cast(tuple[tuple[Number, ...], ...], stacks),
            cast(tuple[Number | None, ...], registers),
            cast(str | None, quote),
            cast(bool, halted),
            cast(int, width),
            cast(int, height),
        ),
        cast(int, progress),
    )


_WORKSPACE_MODEL = WorkspaceModel(
    "fish-v1",
    (
        "x",
        "y",
        "dx",
        "dy",
        "cells",
        "stacks",
        "registers",
        "quote",
        "stopped",
        "width",
        "height",
        "input_cursor",
    ),
)


class _GridImage(NamedTuple):
    rows: tuple[str, ...]
    width: int
    cells: Mapping[tuple[int, int], int]


def _prepare_grid(code: Sequence[str]) -> _GridImage:
    if not code or not (width := max(map(len, code), default=0)):
        raise syntax_error(
            "Fish program cannot be empty",
            "provide a nonempty grid; ; halts immediately",
        )
    cells = {
        (x, y): ord(char) for y, row in enumerate(code) for x, char in enumerate(row)
    }
    return _GridImage(tuple(code), width, MappingProxyType(cells))


class _Machine:
    """Fish execution with immutable public state and a private writable grid."""

    ip_shape = "grid"
    #: ``i`` pushes -1 at EOF and the run goes on (underfed XOR printed -48).
    eof_is_a_value = True

    def __init__(
        self, code: Sequence[str] | _GridImage, io: IO, rng: Randomness | None = None
    ) -> None:
        image = code if isinstance(code, _GridImage) else _prepare_grid(code)
        self.code = image.rows if isinstance(code, _GridImage) else code
        self.io = io
        self._writer = _BufferedOutput()
        self._rng = rng
        self._grid_view: Mapping[tuple[int, int], int] | None = image.cells
        self._core: _Live = (
            0,
            0,
            1,
            0,
            image.cells,
            (None, None, 0),
            None,
            None,
            False,
            image.width,
            len(image.rows),
        )

    @property
    def state(self) -> _Core:
        cells = self.cells
        return _flat((*self._core[:4], cells, *self._core[5:]))

    @state.setter
    def state(self, state: _Core) -> None:
        self._grid_view = MappingProxyType(dict(state[4]))
        self._core = _linked((*state[:4], self._grid_view, *state[5:]))

    @property
    def halted(self) -> bool:
        return self._core[8]

    @property
    def ip(self) -> tuple[int, ...] | None:
        if self.halted:
            return None
        return (self._core[1], self._core[0], self._core[2], self._core[3])

    @property
    def x(self) -> int:
        return self._core[0]

    @property
    def y(self) -> int:
        return self._core[1]

    @property
    def dx(self) -> int:
        return self._core[2]

    @property
    def dy(self) -> int:
        return self._core[3]

    @property
    def cells(self) -> Mapping[tuple[int, int], int]:
        if self._grid_view is None:
            self._grid_view = MappingProxyType(dict(self._core[4]))
        return self._grid_view

    @property
    def stacks(self) -> list[list[Number]]:
        return [
            list(values(stack))
            for stack, _, _ in (*values(self._core[6]), self._core[5])
        ]

    @property
    def registers(self) -> list[Number | None]:
        return [held for _, held, _ in (*values(self._core[6]), self._core[5])]

    @property
    def quote(self) -> str | None:
        return self._core[7]

    @property
    def width(self) -> int:
        return self._core[9]

    @property
    def height(self) -> int:
        return self._core[10]

    @property
    def stack(self) -> list[object]:
        return list(values(self._core[5][0]))

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture logical workspace independently of cycle keys and backing storage."""
        s = self.state
        accepted = self._writer.accepted
        return _WORKSPACE_MODEL.capture(
            x=s[0],
            y=s[1],
            dx=s[2],
            dy=s[3],
            cells=frozenset(s[4].items()),
            stacks=tuple(tuple(stack) for stack in s[5]),
            registers=tuple(s[6]),
            quote=s[7],
            stopped=WorkspaceVariant("pending_output", (s[8], accepted))
            if accepted
            else s[8],
            width=s[9],
            height=s[10],
            input_cursor=self.io.progress(),
        )

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        boundary = self.branching_snapshot()
        return (*boundary, self._writer.accepted) if self._writer.accepted else boundary

    def branching_snapshot(self) -> _State:
        """Return immutable state for exhaustive ``x`` branch search."""
        return _freeze(self.state, self.io.progress())

    def branching_halted(self, state: object) -> bool:
        """Report whether an immutable state has executed ``;``."""
        return bool(cast(_State, state)[8])

    def branching_successors(
        self, state: object, limit: int
    ) -> tuple[_State, ...] | None:
        """Return every random successor, or ``None`` at input."""
        if limit < 1:
            return None
        current = cast(_State, state)
        if self.branching_halted(current):
            return (current,)
        core, progress = _thaw(current)
        command = _character(core[4].get((core[0], core[1]), 0))
        interpreting = core[7] is None
        if interpreting and command == "i":
            return None
        choices = range(4) if interpreting and command == "x" else range(1)
        if len(choices) > limit:
            return None
        successors = []
        for choice in choices:
            moved, _effect = _advance(core, random_dir=choice)
            successors.append(_freeze(moved, progress))
        return tuple(successors)

    def step(self) -> None:
        """Execute one instruction, reading, drawing and writing as the shell.

        The transition is :func:`_advance`; this method supplies ``i``'s
        value, ``x``'s draw, and the effect's write.
        """
        if self.halted:
            return
        core = self._core
        command = _character(core[4].get((core[0], core[1]), 0))
        interpreting = core[7] is None
        char_input: int | None = None
        if interpreting and command == "i":
            try:
                char_input = self.io.input_char()
            except EOFError:
                char_input = None
        random_dir = draw(self._rng, 4) if interpreting and command == "x" else None
        core, effect, write = _tick(core, command, char_input, random_dir)
        if effect is not None:
            kind, value = effect
            text = cast(str, value)
            if kind == "char":
                self._writer.write(
                    self.io, text, first=lambda: self.io.print_char(text)
                )
            else:
                self._writer.write(self.io, text)
        if write is not None:
            self._grid_view = None
            key, number = write
            cells = core[4]
            if isinstance(cells, dict):
                cells[key] = number
            else:
                owned = (
                    cells.copy() if isinstance(cells, MappingProxyType) else dict(cells)
                )
                owned[key] = number
                core = (*core[:4], owned, *core[5:])
        self._core = core


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Retain the prepared grid and bind invocation-owned randomness."""
    if not isinstance(source, list):
        raise TypeError("fish machines require split text source")
    if options.keys() - {"rng"}:
        raise TypeError("fish machines accept only the rng runtime option")
    image = _prepare_grid(source)
    return RandomRuntimePlan.driven(
        partial(_Machine, image), policy=CAPABILITIES.completion
    ).bind(options.get("rng"))


def _execute(
    code: list[str], io: IO, rng: Randomness | None = None
) -> CompletionReport:
    """Execute a Fish codebox until ``;``."""
    machine = _Machine(code, io, rng)
    return drive(machine, policy=CAPABILITIES.completion)


def run(code: list[str], io: IO, rng: Randomness | None = None) -> None:
    """Execute a Fish codebox until ``;``."""
    _execute(code, io, rng)


if __name__ == "__main__":
    script_main(run, shape="strip")
