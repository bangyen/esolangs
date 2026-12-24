"""Walk a state machine over the inputs, one read and one print for all states.

The stack holds a 1 for each input after the first and, over them, the state's
code.  A round reads the input over that and pops it, then the code, through a
diagram whose leaves are the next states' lanes.  A lane pops the count: a 1
goes up, to push the lane's code and run back west along row 1, and the 0 an
empty stack gives goes down, to push the lane's answer and print.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from itertools import pairwise

from esolangs.generation.machine import Machine, numberings
from esolangs.languages.bifunge._commands import Command

type _Cells = dict[tuple[int, int], int]
#: A diagram node: the states its codes lead to, None for no state's.
type _Node = tuple[int | None, ...]

_DIGITS = (Command.ZERO, Command.ONE)


def walk(
    found: Machine, n: int, read: Sequence[int], tail: Sequence[int]
) -> list[bytearray]:
    """Return the smallest grid of ``found`` over the state orders tried."""
    return min(
        (_draw(drawn, n, read, tail) for drawn in _orders(found)),
        key=lambda grid: len(grid) * max(map(len, grid)),
    )


def _orders(found: Machine) -> Iterator[Machine]:
    """Yield ``found`` as numbered, by age, and by both backwards."""
    for drawn in (found, *numberings(found)):
        yield drawn
        last = len(drawn.answers) - 1
        zero, one = (
            tuple(None if to is None else last - to for to in reversed(half))
            for half in drawn.moves
        )
        yield Machine((zero, one), drawn.answers[::-1], last - drawn.start)


def _draw(
    found: Machine, n: int, read: Sequence[int], tail: Sequence[int]
) -> list[bytearray]:
    states = len(found.answers)
    bits = max(1, (states - 1).bit_length())
    # Codes run from the top by their bits as popped, a 1 going up.
    size = 1 << bits
    halves: list[_Node] = []
    for half, other in (found.moves, found.moves[::-1]):
        to = tuple(b if a is None else a for a, b in zip(half, other, strict=True))
        halves.append(to + (None,) * (size - states))
    zero, one = halves
    levels: list[list[_Node]] = [[one + zero]]
    for _ in range(bits):
        below = dict.fromkeys(
            _filled(part) for node in levels[-1] for part in _parts(node)
        )
        levels.append([*below])
    levels.append([(state,) for state in range(states)])
    height = 3 * max(map(len, levels))
    # Rows 0 and 1 are the way in and the way back.
    bottom = height + 1
    cells: _Cells = {(1, 0): Command.DOWN}
    root = min(range(3, bottom, 3), key=lambda row: _fold({}, read, 0, bottom, row))
    x = _fold(cells, read, 0, bottom, root) + 1
    rows = [root]
    for level, nexts in pairwise(levels):
        slot = {node: 3 * at + 3 for at, node in enumerate(nexts)}
        wires: dict[int, list[int]] = {}
        for row, node in zip(rows, level, strict=True):
            cells[row, x] = Command.VERTICAL
            for out, part in zip((row - 1, row + 1), _parts(node), strict=True):
                cells[out, x] = Command.RIGHT
                wires.setdefault(slot[_filled(part)], []).append(out)
        x = _channels(cells, wires, x + 1)
        rows = [*slot.values()]
    # The lanes: the count, then the code or the answer.
    back = x + bits + 1
    for state, row in enumerate(rows):
        cells[row, x] = Command.VERTICAL
        cells[row - 1, x] = cells[row + 1, x] = Command.RIGHT
        for at, digit in enumerate(_code(state, bits), x + 1):
            cells[row - 1, at] = digit
        cells[row - 1, back] = Command.UP
        cells[row + 1, x + 1] = _DIGITS[bool(found.answers[state])]
        cells[row + 1, back + 1] = Command.DOWN
    cells[1, back] = Command.LEFT
    cells[bottom, back + 1] = Command.RIGHT
    cells[bottom, back + 2] = Command.UP
    _fold(cells, tail, back + 2, bottom, None, down=False)
    pushes = [Command.ONE] * (n - 1) + _code(found.start, bits)
    for at, push in enumerate(pushes):
        cells[0, at] = push
    cells[0, len(pushes)] = Command.DOWN
    cells[1, len(pushes)] = Command.LEFT
    grid = [bytearray() for _ in range(max(y for y, _ in cells) + 1)]
    for (y, at), op in sorted(cells.items()):
        grid[y] = grid[y].ljust(at, b"\0") + bytes([op])
    return grid


def _parts(node: _Node) -> tuple[_Node, _Node]:
    """Return what ``node`` leads to on a 1 and on a 0."""
    half = len(node) // 2
    return node[:half], node[half:]


def _filled(node: _Node) -> _Node:
    """Give the codes of no state a neighbour's way."""
    known = [to for to in node if to is not None]
    return tuple(known[-1] if to is None else to for to in node) if known else node


def _code(state: int, bits: int) -> list[Command]:
    """Return the pushes of ``state``'s code: its last bit pops first."""
    return [_DIGITS[not state >> at & 1] for at in range(bits)]


def _channels(cells: _Cells, wires: dict[int, list[int]], x: int) -> int:
    """Bring each child's wires onto its row; return the column after them.

    Wires cross on NOPs, so children whose spans do not meet share a column.
    """
    ends: list[int] = []
    spans = sorted(
        (min(row, *outs), max(row, *outs), row) for row, outs in wires.items()
    )
    for low, high, row in spans:
        at = next((i for i, end in enumerate(ends) if end < low), len(ends))
        ends[at : at + 1] = [high]
        for out in wires[row]:
            cells[out, x + at] = Command.DOWN if out < row else Command.UP
        cells[row, x + at] = Command.RIGHT
    return x + len(ends)


def _fold(
    cells: _Cells,
    ops: Sequence[int],
    x: int,
    bottom: int,
    leave: int | None,
    *,
    down: bool = True,
) -> int:
    """Lay ``ops`` up and down columns from ``x`` over rows 2 to ``bottom``.

    The pointer enters row 2 going down, or the row above the last going up.  It
    leaves east on row ``leave``, if any.  Return the last column.
    """
    at = 0
    row, step = (2, 1) if down else (bottom - 1, -1)
    while True:
        end = bottom if step > 0 else 2
        stop = end + step if leave is None else leave
        if len(ops) - at <= (stop - row) * step:
            for op in ops[at:]:
                cells[row, x] = op
                row += step
            if leave is not None:
                cells[leave, x] = Command.RIGHT
            return x
        while row != end:
            cells[row, x] = ops[at] if at < len(ops) else Command.NOP
            at += 1
            row += step
        cells[end, x] = Command.RIGHT
        x, step = x + 1, -step
        cells[end, x] = Command.DOWN if step > 0 else Command.UP
        row = end + step
