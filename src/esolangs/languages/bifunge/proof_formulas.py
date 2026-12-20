"""Exact execution terms for Bifunge playfields from n=2."""

from __future__ import annotations

from esolangs.generation.grid import grid_area
from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.generator import _bifunge_chunks
from esolangs.languages.bifunge.interpreter import _parse

_State = tuple[int, int, int, int]

_TURNS: dict[int, tuple[tuple[int, int], ...]] = {
    Command.RIGHT: ((0, 1),),
    Command.LEFT: ((0, -1),),
    Command.DOWN: ((1, 0),),
    Command.UP: ((-1, 0),),
    Command.HORIZONTAL: ((0, 1), (0, -1)),
    Command.VERTICAL: ((1, 0), (-1, 0)),
}
#: Bits a command adds to the stack.
_STACK: dict[int, int] = {
    **dict.fromkeys((Command.ZERO, Command.ONE, Command.INPUT), 1),
    **dict.fromkeys((Command.AND, Command.OR, Command.XOR), -1),
    **dict.fromkeys((Command.HORIZONTAL, Command.VERTICAL, Command.OUTPUT), -1),
}


def scaling_cells(n: int, _program: str = "") -> int:
    """Exact worst-case text cell count for Bifunge at arity ``n``."""
    # Exhaustive through n=4, then the lesser shared-tail tree at m = n.
    small = (272, 476, 680, 884, 1224, 1564, 2176, 3808)
    if n < 8:
        return small[n - 1]
    # A chunk program's shape depends only on which inputs matter: AND needs all.
    table = "0" * ((1 << n) - 1) + "1"
    chunks = [
        grid_area(program)
        for m in range(n // 2 - 1, n // 2 + 2)
        if (program := _bifunge_chunks(table, m)) is not None
    ]
    return min([*chunks, *small[n - 1 : n]])


def execution_terms(_: int, program: str) -> dict[str, int]:
    """Return the longest path ``E`` from ``(0, 0)``."""
    return {"E": _walk(program)[(0, 0, 0, 1)]}


def workspace_terms(_: int, program: str) -> dict[str, int]:
    """I: the widest instruction pointer, and S: the deepest stack, on any path."""
    states = _walk(program)
    grid = _parse(program.splitlines())
    deepest: dict[_State, int] = dict.fromkeys(states, 0)
    # A longer path to the halt means an earlier state: each before its children.
    for state in sorted(states, key=lambda state: -states[state]):
        op, children = _step(grid, state)
        # Popping an empty stack leaves it empty.
        after = max(0, deepest[state] + _STACK.get(op, 0))
        for child in children:
            deepest[child] = max(deepest[child], after)
    return {
        "I": max(
            sum(max(1, part.bit_length()) + (part < 0) for part in state)
            for state in states
        ),
        "S": max(deepest.values()),
    }


def _step(grid: tuple[bytes, ...], state: _State) -> tuple[int, tuple[_State, ...]]:
    """Return the command under the pointer and the states it can lead to."""
    y, x, dy, dx = state
    # Rows are trimmed to their own width; past the end is a NOP.
    op = grid[y][x] if x < len(grid[y]) else Command.NOP
    if op == Command.HALT:
        return op, ()
    rows, cols = len(grid), max(map(len, grid))
    return op, tuple(
        ((y + ndy) % rows, (x + ndx) % cols, ndy, ndx)
        for ndy, ndx in _TURNS.get(op, ((dy, dx),))
    )


def _walk(program: str) -> dict[_State, int]:
    """Map each reachable state of the loop-less playfield to its longest path."""
    grid = _parse(program.splitlines())
    memo: dict[_State, int] = {}
    start: _State = (0, 0, 0, 1)
    stack: list[tuple[_State, bool]] = [(start, False)]
    while stack:
        state, expanded = stack.pop()
        if state in memo:
            continue
        _, children = _step(grid, state)
        if expanded or not children:
            memo[state] = 1 + max((memo[child] for child in children), default=0)
        else:
            stack.append((state, True))
            stack.extend((child, False) for child in children if child not in memo)
    return memo
