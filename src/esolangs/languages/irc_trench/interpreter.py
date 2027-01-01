"""Interpreter for IRC trench, esolangs.org oldid 207309.

The page's title is "Would you rather read IRC logs while dying in a trench
or die in a trench while reading IRC logs?".

Syntax and execution:
    The program is a grid of characters.
    Every layer is a copy of the grid with its own pointer, starting at the
    top-left heading right.  Layer 0, the bottommost, is running and its
    pointer moves one cell after each instruction; every other layer starts
    halted and moves only by ``^``.  All layers share one bit stack, and
    popping it empty gives 0.  The run halts when layer 0 halts or any
    pointer leaves the grid.

Commands (``k`` is the layer executing, ``k+1`` the layer above it):
    ``!`` execute the cell under layer ``k+1``'s pointer, as layer ``k+1``
    ``^`` move layer ``k+1``'s pointer one cell, unless that layer is halted
    `` ` `` turn layer ``k``'s pointer clockwise
    ``,`` resume layer ``k+1``; skip the next cell if it was running
    ``.`` halt layer ``k+1``; skip the next cell if it was halted
    ``@`` skip the next cell if ``k`` is 0
    ``_`` halt layer ``k``
    ``1`` ``0`` push the bit; ``~`` pop and print it; ``?`` read and push one
    ``#`` pop; skip the next cell if the bit is 0

Input/output:
    ``?`` reads one character, ``0`` or ``1``; at EOF it pushes 0.  ``~``
    prints ``0`` or ``1``.

Errors:
    ArgumentError: ``?`` reading a character other than ``0`` or ``1``.
    HaltError: a skip that fires while a layer above 0 executes.

Decisions:
    * ``!`` executes the cell as the upper layer: ``@`` ("if the current
      layer is the bottommost one") can only fail that way, and only that
      way do the infinite layers' pointers ever move.  A chain of ``!``
      takes one step per layer, so an endless chain runs out the budget.
    * ``!`` ignores whether the layer above is halted: unlike ``^``, the
      page gives it no condition.
    * A skip is layer 0's pointer moving twice.  A skip fired above layer 0
      raises: those pointers never move by themselves, so "next" is unset.
    * The page names no other characters; they do nothing.
    * Ragged lines are padded with spaces to the longest line, which bounds
      the grid.
    * ``?`` at EOF pushes 0, as popping an empty stack "returns 0"; the
      page gives input no EOF rule.
"""

from collections.abc import Mapping
from typing import Any

from esolangs.exceptions import ArgumentError, HaltError
from esolangs.languages.irc_trench.lifecycle import CAPABILITIES
from esolangs.runtime._drive import drive
from esolangs.runtime._entry import script_main
from esolangs.runtime._lifecycle import CompletionReport
from esolangs.runtime._lines import source_lines
from esolangs.runtime._machine import RuntimePlan
from esolangs.runtime._program import RunnerProgram
from esolangs.runtime._state import WorkspaceModel, WorkspaceSnapshot
from esolangs.runtime.io import IO

#: A layer's ``(row, col, heading, running)``; heading 0 is right, and each
#: clockwise turn adds 1.
type _Layer = tuple[int, int, int, bool]

#: ``(row, col)`` steps by heading.
_STEP = ((0, 1), (1, 0), (0, -1), (-1, 0))

#: Every layer above 0 until it is first changed.
_IDLE: _Layer = (0, 0, 0, False)

_WORKSPACE = WorkspaceModel(
    "irc-trench-v1", ("layers", "stack", "depth", "input_cursor")
)


def _move(layer: _Layer, size: tuple[int, int]) -> _Layer | None:
    """Return ``layer`` one cell on, or None once it leaves the grid."""
    row, col, heading, running = layer
    dr, dc = _STEP[heading]
    row, col = row + dr, col + dc
    if 0 <= row < size[0] and 0 <= col < size[1]:
        return row, col, heading, running
    return None


def _advance(
    cell: str,
    depth: int,
    current: _Layer,
    upper: _Layer,
    size: tuple[int, int],
    top: int,
    bit: int,
) -> tuple[bool, _Layer, _Layer | None, bool, int | None, bool]:
    """Execute ``cell`` as layer ``depth``.

    Returns whether it was ``!`` (the next step executes layer
    ``depth + 1``), the layer's and the upper layer's new states (None: the
    upper pointer left the grid), whether to pop, the bit to push, and
    whether to skip.  The caller read ``bit`` for ``?``, peeked ``top``, and
    moves layer 0 afterwards.
    """
    row, col, heading, running = current
    pop, push, skip = False, None, False
    new_upper: _Layer | None = upper
    if cell == "!":
        return True, current, upper, False, None, False
    if cell == "^":
        if upper[3]:
            new_upper = _move(upper, size)
    elif cell == "`":
        heading = (heading + 1) % 4
    elif cell == ",":
        skip = upper[3]
        new_upper = (*upper[:3], True)
    elif cell == ".":
        skip = not upper[3]
        new_upper = (*upper[:3], False)
    elif cell == "@":
        skip = depth == 0
    elif cell == "_":
        running = False
    elif cell in ("0", "1"):
        push = int(cell)
    elif cell == "?":
        push = bit
    elif cell == "~":
        pop = True
    elif cell == "#":
        pop, skip = True, top == 0
    return False, (row, col, heading, running), new_upper, pop, push, skip


class _Machine:
    """The grid, the touched layers, the bit stack and the ``!`` depth."""

    ip_shape = "grid"

    def __init__(self, code: str, io: IO) -> None:
        lines = source_lines(code)
        width = max(map(len, lines), default=0)
        self.grid = tuple(line.ljust(width) for line in lines)
        self.size = (len(self.grid), width)
        self.io = io
        # Layers past the list's end are untouched, so idle.
        self.layers: list[_Layer] = [(0, 0, 0, True)]
        self.stack: list[int] = []
        self.depth = 0
        self.halted = not (self.size[0] and self.size[1])

    def _layer(self, k: int) -> _Layer:
        return self.layers[k] if k < len(self.layers) else _IDLE

    def _set(self, k: int, layer: _Layer) -> None:
        if k >= len(self.layers):
            if layer == _IDLE:
                return
            self.layers.extend([_IDLE] * (k + 1 - len(self.layers)))
        self.layers[k] = layer

    @property
    def ip(self) -> tuple[int, ...]:
        """Layer 0's pointer and the ``!`` depth being executed."""
        row, col, heading, _ = self.layers[0]
        return (row, col, heading, self.depth)

    @property
    def memory(self) -> list[int]:
        """The bit stack, bottom first."""
        return list(self.stack)

    def _touched(self) -> tuple[_Layer, ...]:
        """The layers up to the last one off its idle state."""
        layers = self.layers
        end = len(layers)
        while end > 1 and layers[end - 1] == _IDLE:
            end -= 1
        return tuple(layers[:end])

    def snapshot(self) -> tuple[object, ...]:
        """Return the complete internal state, hashable for cycle detection."""
        return (self._touched(), tuple(self.stack), self.depth, self.io.progress())

    def workspace_snapshot(self) -> WorkspaceSnapshot:
        """Capture the layers, stack, ``!`` depth and input cursor."""
        return _WORKSPACE.capture(
            layers=self._touched(),
            stack=tuple(self.stack),
            depth=self.depth,
            input_cursor=self.io.progress(),
        )

    def step(self) -> None:
        """Execute one cell, or one hop of a ``!`` chain."""
        if self.halted:
            return
        depth = self.depth
        current = self._layer(depth)
        cell = self.grid[current[0]][current[1]]
        bit = self._read() if cell == "?" else 0
        stack = self.stack
        chained, current, upper, pop, push, skip = _advance(
            cell,
            depth,
            current,
            self._layer(depth + 1),
            self.size,
            stack[-1] if stack else 0,
            bit,
        )
        if chained:
            self.depth = depth + 1
            return
        if skip and depth:
            raise HaltError(f"{cell!r} skips while layer {depth} executes")
        if pop:
            popped = stack.pop() if stack else 0
            if cell == "~":
                self.io.print_char(str(popped))
        if push is not None:
            stack.append(push)
        self.depth = 0
        self._set(depth, current)
        if upper is None:
            self.halted = True
            return
        self._set(depth + 1, upper)
        bottom: _Layer | None = self.layers[0]
        for _ in range(1 + skip):
            if bottom is None or not bottom[3]:
                break
            bottom = _move(bottom, self.size)
        if bottom is None or not bottom[3]:
            self.halted = True
        else:
            self.layers[0] = bottom

    def _read(self) -> int:
        try:
            char = chr(self.io.input_char())
        except EOFError:
            return 0
        if char not in "01":
            raise ArgumentError(f"? reads 0 or 1, not {char!r}")
        return int(char)


def prepare_machine(source: RunnerProgram, options: Mapping[str, Any]) -> RuntimePlan:
    """Bind text; each IO port receives fresh machine state."""
    if not isinstance(source, str):
        raise TypeError("machines require text source")
    if options:
        raise TypeError("machines accept no runtime options")

    text = source
    return RuntimePlan(lambda io: _Machine(text, io), lambda io: _execute(text, io))


def _execute(code: str, io: IO) -> CompletionReport:
    """Return completion after the machine halts."""
    return drive(_Machine(code, io), policy=CAPABILITIES.completion)


def run(code: str, io: IO) -> None:
    """Run ``code`` to completion on ``io``."""
    _execute(code, io)


if __name__ == "__main__":
    script_main(run)
