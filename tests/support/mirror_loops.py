"""Loops on a tape cell, drawn on a grid for languages with mirrors.

The beam runs right along the top row.  ``\\`` turns right into down and left
into up; ``/`` turns right into up and left into down.  Both work backwards.
"""

from __future__ import annotations

from typing import NamedTuple


class Glyphs(NamedTuple):
    """How a language tests a cell and steps over a mirror."""

    #: Goes on right on a 0.  Any other cell leaves by the mirror at ``drop``.
    test: str
    drop: int
    #: Steps over the next command; it may assume that the cell is 0.
    skip: str
    #: Turns a 1 into a 0 and back, if ``skip`` needs the 0.
    flip: str = ""


def draw(code: str, glyphs: Glyphs) -> list[str]:
    """Return the grid for ``code``, whose ``[`` and ``]`` are loops on a cell."""
    stack: list[list[list[str]]] = [[[""]]]
    for char in code:
        if char == "[":
            stack.append([[""]])
        elif char == "]":
            body = _beside(stack.pop())
            stack[-1] += [_loop(body, glyphs), [""]]
        else:
            stack[-1][-1][0] += char
    return _beside(stack.pop())


def _beside(blocks: list[list[str]]) -> list[str]:
    height = max(map(len, blocks))
    rows = [""] * height
    for block in blocks:
        width = len(block[0])
        for nth in range(height):
            rows[nth] += (block[nth] if nth < len(block) else "").ljust(width)
    return rows


def _loop(body: list[str], glyphs: Glyphs) -> list[str]:
    """Return a block that enters the body below by one merge and leaves by another."""
    test, drop, skip, flip = glyphs
    cells: dict[tuple[int, int], str] = {}

    def put(row: int, col: int, text: str) -> None:
        for nth, char in enumerate(text):
            cells[row, col + nth] = char

    # Column 0 carries the way back up.
    down = 1 + drop
    top = 1 + len(flip)
    first = down + 1 + len(flip)
    end = first + len(body[0])
    back = end + drop
    out = end + len(test)
    bottom = max(top + len(body), top + 1 + len(flip))
    put(0, 1, test)
    put(0, out - 1, skip + "/")
    for nth, char in enumerate(flip):
        put(1 + nth, down, char)
        put(top + 1 + nth, back, char)
    put(top, 0, "/")
    put(top, down - 1, skip + "\\" + flip)
    for nth, row in enumerate(body):
        put(top + nth, first, row)
    put(top, end, test + "/")
    put(bottom, 0, "\\")
    put(bottom, back, "/")
    return [
        "".join(cells.get((row, col), " ") for col in range(out + 1))
        for row in range(bottom + 1)
    ]
