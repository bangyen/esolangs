"""Exact execution terms for Bifunge playfields from n=2."""

from __future__ import annotations

from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.interpreter import _parse

_State = tuple[int, int, int, int]


def scaling_cells(n: int, _program: str = "") -> int:
    """Exact worst-case text cell count for Bifunge at arity ``n``."""
    # Exhaustive through n=4; from n=5 the lesser shared-tail tree at m = n.
    small = (272, 476, 680, 884, 1224, 1564, 2176, 3808, 6996, 13464, 26000)
    if n <= 11:
        return small[n - 1]
    width = 2 * (1 << (n // 2)) + 1
    height = 4 * (1 << ((n - 1) // 2))
    top = 2 if n <= 15 else 1 + (n % 2)
    # The pair-leaf tree; its quad-leaf race only lowers it.
    return 4 * width * (height + top)


def execution_terms(_n: int, program: str) -> dict[str, int]:
    """Return longest path ``E`` on the loop-less playfield DAG from ``(0, 0)``."""
    grid = _parse(program.splitlines())
    rows, cols = len(grid), max(map(len, grid))
    memo: dict[_State, int] = {}
    start: _State = (0, 0, 0, 1)
    stack: list[tuple[_State, bool]] = [(start, False)]
    while stack:
        state, expanded = stack.pop()
        if state in memo:
            continue
        y, x, dy, dx = state
        # Rows are trimmed to their own width; past the end is a NOP.
        op = grid[y][x] if x < len(grid[y]) else Command.NOP
        if op == Command.HALT:
            memo[state] = 1
            continue
        if op == Command.RIGHT:
            dirs: tuple[tuple[int, int], ...] = ((0, 1),)
        elif op == Command.LEFT:
            dirs = ((0, -1),)
        elif op == Command.DOWN:
            dirs = ((1, 0),)
        elif op == Command.UP:
            dirs = ((-1, 0),)
        elif op == Command.HORIZONTAL:
            dirs = ((0, 1), (0, -1))
        elif op == Command.VERTICAL:
            dirs = ((1, 0), (-1, 0))
        else:
            dirs = ((dy, dx),)
        children = tuple(
            ((y + ndy) % rows, (x + ndx) % cols, ndy, ndx) for ndy, ndx in dirs
        )
        if expanded:
            memo[state] = 1 + max(memo[child] for child in children)
        else:
            stack.append((state, True))
            stack.extend((child, False) for child in children if child not in memo)
    return {"E": memo[start]}
