"""A symmetric table drawn as a counter: the inputs count, the count looks up.

A gate takes wires of any width and answers for all their bits at once, so a
carry is one AND over the bit and the low half of the count.  The counter of
``2k`` bits splits its count, increments the low half, carries into the high
half's increment and joins the two; one bit is an XOR.  Each essential port
calls it down the lookup's staircase.  A last function splits the count into
bits and halves a table of ``n + 1`` answers, padded to a power of two, with
the lookup's own functions.

The count runs most significant bit first: a call takes the wire from its
upper left and the port from its left, in the body's row order.
"""

from __future__ import annotations

from itertools import islice
from typing import TYPE_CHECKING

from esolangs.languages.circuit_diagram.generator.folded_table import (
    MAX_BLOCK,
    FoldedTable,
    _define,
    _names,
    _selection,
)

if TYPE_CHECKING:
    from collections.abc import Sequence


class _Canvas:
    """Cells drawn in any order, rendered as rows."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def put(self, row: int, col: int, text: str) -> None:
        for at, char in enumerate(text, col):
            self.cells[row, at] = char

    def run(self, row: int, start: int, stop: int) -> None:
        """Draw a dash on each cell of ``[start, stop)`` still empty."""
        for col in range(start, stop):
            self.cells.setdefault((row, col), "-")

    def lines(self) -> list[str]:
        rows = sorted({row for row, _ in self.cells})
        ends = {row: max(c for r, c in self.cells if r == row) for row in rows}
        return [
            "".join(self.cells.get((row, col), " ") for col in range(ends[row] + 1))
            for row in rows
        ]


def _increment(name: str, inner: str, half: int) -> list[str]:
    """Define the counter of ``2 * half`` bits from the one of ``half``.

    The low half meets the bit twice, at its own call and at the carry's
    AND below, so it crosses the bit's row; the carry crosses the low
    call's output on its way up to the high call.
    """
    feed = f"-{2 * half}-<"
    left = len(feed)
    call = left + 6
    canvas = _Canvas()
    canvas.put(1, 0, feed)
    canvas.put(0, left, f".-{half}-" if half > 1 else ".")
    canvas.put(0, call + 3, inner + ".")
    canvas.put(1, call + 2, ".  >-:")
    canvas.put(2, left, ".")
    canvas.put(2, call, inner + "-=-.")
    canvas.put(3, left, "=-.")
    canvas.put(3, call - 1, ".  |")
    canvas.put(4, left, ".--a")
    canvas.put(4, call + 2, ".")
    canvas.run(0, left, call + 3)
    canvas.run(2, left, call)
    canvas.run(3, 0, call)
    canvas.run(4, left, call + 2)
    return _define(name, *canvas.lines())


def _answer(name: str, source: str, halvings: Sequence[str], width: int) -> list[str]:
    """Define the count's answer: its low bits halve the table in turn.

    A split tree puts bit ``i`` on row ``2 * i``, and the table steps down
    them two columns a bit.
    """
    canvas = _Canvas()
    leaves: dict[int, int] = {}

    def split(size: int, first: int, row: int, col: int) -> None:
        if size == 1:
            canvas.put(row, col, ".")
            leaves[first] = col
            return
        feed = f"-{size}-<" if col == 0 else f".-{size}-<"
        canvas.put(row, col, feed)
        half = size // 2
        for sign, start in ((-1, first), (1, first + half)):
            at = col + len(feed)
            for step in range(1, half):
                canvas.put(row + sign * step, at, "/" if sign < 0 else "\\")
                at += 1
            split(half, start, row + sign * half, at)

    split(width, 0, width - 1, 0)
    first = width - len(halvings)
    leaf = max(leaves.values())
    if first:
        # Past the leaves: one under the table's call would be a second input.
        gate = leaf + len(source) + 2
        canvas.put(2 * first - 1, gate - len(source) - 1, source + ".")
    else:
        # Two free rows above the tree, and a diagonal a corner would join
        # to the leaf: three columns narrower.
        gate = leaf + 2
        canvas.put(-2, leaf - len(source), source + ".")
        canvas.put(-1, leaf + 1, "\\")
    for bit, halving in enumerate(halvings, first):
        canvas.run(2 * bit, leaves[bit], gate)
        # A call drives the corner below it, up and left of the next call.
        canvas.put(2 * bit, gate, halving + ("" if bit + 1 < width else "-:"))
        canvas.put(2 * bit + 1, gate + 1, "." if bit + 1 < width else "")
        gate += 2
    return _define(name, *canvas.lines())


class CountedTable:
    """One counter drawing of a table symmetric in its ``used`` ports."""

    prefix = ""

    def __init__(self, outputs: str, used: Sequence[int], ports: int) -> None:
        """Draw ``outputs`` by the count of ones among ``used``."""
        address = len(used).bit_length()
        width = 1 << (address - 1).bit_length()
        table = outputs.ljust(1 << address, "0")
        self.text: list[str] = []
        best: tuple[int, int] | None = None
        for block in range(1, min(MAX_BLOCK, address) + 1):
            lookup = FoldedTable(table, range(address), address, block)
            taken = 3 + len(lookup.blocks) + address
            function, *halvings = islice(_names(), taken - address - 1, taken)
            spare = islice(_names(), taken, None)
            lines = lookup.definitions()
            counter = "x"
            for level in range(width.bit_length() - 1):
                inner, counter = counter, next(spare)
                lines += _increment(counter, inner, 1 << level)
            final = next(spare)
            source = lookup.source + function
            lines += _answer(final, source, halvings[::-1], width)
            feed = f"{width}-" + ("." if used[0] == 0 else "-.")
            least = max(map(len, lines))
            for room in range(least, least + 2 * len(used) + 8):
                rows = _selection(
                    [counter] * len(used), used, ports, 1 + len(feed), room
                )
                # The selection ends at an output; the answer goes before it.
                rows[-1] = rows[-1][:-1] + final + "-:"
                drawn = [*lines, "(-" + feed, *rows]
                size = (len(drawn) * max(map(len, drawn)), sum(map(len, drawn)))
                if best is None or size < best:
                    best, self.text = size, drawn

    def bounds(self) -> tuple[int, int]:
        """Return the drawing's height and width."""
        return len(self.text), max(map(len, self.text))

    def render(self) -> str:
        """Return the drawing."""
        return "\n".join(self.text)
