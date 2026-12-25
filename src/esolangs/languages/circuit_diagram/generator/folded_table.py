"""A lookup drawn with functions: one wide wire the inputs read down to a bit.

One-letter functions append a block of table bits to a wire, so a table row is
a run of letters; a body's ``:`` rows join into one wire.  A whole table is
then read as a queue (:mod:`.queued_table`).  The few entries an adder leaves
(:mod:`.summed`) are halved instead, 6 rows an input: each input splits the wire
and calls the next smaller function on both halves.

Halving reads XOR-transform (algebraic normal form) coefficients: the last
halving is ``a XOR (b AND s)``, one NOT and one NAND driving one wire, where a
plain selector needs a third gate and a merge.  The first input read selects
between adjacent wires, so the table's address bits are reversed.

Every label is numeric and the upper half is labelled: the interpreter expands
symbolic labels in place, which would shift a drawn row, and visits gates from
the top, before the split below has fixed that half's width.
"""

from __future__ import annotations

from functools import cache
from itertools import accumulate, islice, pairwise
from math import prod
from typing import TYPE_CHECKING

from esolangs.languages.circuit_diagram.generator.queued_table import (
    QUEUE_INPUTS,
    queue_frame,
    queue_names,
    queue_wires,
)

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Iterator, Sequence

# Not the built-in gates, the clock, or ``n``, which labels any width.
_LETTERS = "bcdefghijklmpqrsuvwyzBCDEFGHIJKLMNPQRSTUVWYZ"
#: Longest block a letter names: six bits would need two-letter names.
MAX_BLOCK = 5


def _names() -> Iterator[str]:
    yield from _LETTERS
    for first in _LETTERS:
        for second in _LETTERS:
            yield first + second


def _coefficients(table: str, inputs: int) -> str:
    """Return the table's XOR transform in bit-reversed address order."""
    size = 1 << inputs
    full = (1 << size) - 1
    order = [0]
    for _ in range(inputs):
        order = [2 * i for i in order] + [2 * i + 1 for i in order]
    # Row 0 is the most significant digit, so a lower half sits to the right.
    word = int("".join([table[i] for i in order]), 2)
    for level in range(inputs):
        step = 1 << level
        word ^= (word >> step) & full // ((1 << step) + 1)
    return f"{word:0{size}b}"


def _row_lengths(size: int, block: int, room: int) -> tuple[int, int, int]:
    """Return rows, single-bit letters and letters in the first row.

    Each row starts with one bit.  The short row comes first: it also settles
    first, so the rows join in order either way.
    """
    rows = -(-size // (block * room + 1))
    while sum(divmod(size - rows, block)) > rows * room:
        rows += 1
    blocks, singles = divmod(size - rows, block)
    return rows, singles, blocks + singles - (rows - 1) * room


def _define(name: str, *body: str) -> list[str]:
    return ["{" + name, *body, "}"]


def _halving(name: str, inner: str, half: int) -> list[str]:
    """Split a wire of ``2 * half`` and call ``inner`` on both halves."""
    feed = f"-{2 * half}-<"
    margin = " " * len(feed)
    label = str(half)
    run = max(5, 3 + len(label))
    return _define(
        name,
        f"{margin}.-{label}{'-' * (run - 2 - len(label))}{inner}-:",
        f"{feed}{' ' * (run - 1)}/",
        f"{margin}.{'-' * (run - 3)}=-{inner}-:",
        f"{'-' * (len(feed) + run - 3)}.-.",
    )


def _selection(
    names: Sequence[str],
    used: Sequence[int],
    ports: int,
    start: int,
    room: int,
    negated: Collection[int] = (),
) -> list[str]:
    """Feed each used port to its halving gate, down a staircase from ``start``.

    ``names`` runs from the widest wire to the last.  A step moves two columns
    right; where the next gate would pass ``room`` the wire returns left on a
    row of its own.  An ignored port's row only passes the wire down, and a
    ``negated`` port goes through a NOT.
    """
    rows: list[str] = []
    column = start  # where the wire waits, up and to the left of the next gate
    gates = dict(zip(used, names, strict=True))
    waiting = [*map(len, names[1:]), None]
    for port in range(ports):
        name = gates.get(port)
        if name is None:
            rows.append(f"-{' ' * (column - 1)}." if waiting else "-")
            continue
        row = ("-~" if port in negated else "--") + "-" * (column - 1) + name
        following = waiting.pop(0)
        if following is None:
            rows.append(row + "-:")
            continue
        if len(row) + 1 + following + 2 > room:
            # One dash on: a gate drives a single cell, and the return row's
            # corner would be a second.
            # A corner diagonal to a NOT would be its second output.
            column = 3 if negated else 2
            rows += [row + "-.", f"{' ' * column}.{'-' * (len(row) - column)}."]
        elif port + 1 not in gates:
            rows.append(row + "-.")
            column = len(row) + 1
        else:
            rows.append(row + ".")
            column = len(row)
    return rows


class FoldedTable:
    """Price one function-built lookup before drawing it."""

    def __init__(
        self,
        table: str,
        used: Sequence[int],
        ports: int,
        block: int,
        room: int | None = None,
        *,
        queued: bool = False,
    ) -> None:
        """Cut the coefficients, or a queue's wires, into ``block``-bit letters."""
        bits = (queue_wires if queued else _coefficients)(table, len(used))
        best = best_room(len(used), ports, block, queued=queued)
        room = best if room is None else max(best, room)
        letters = (room - 3) // 2
        rows, singles, first = _row_lengths(len(bits), block, letters)
        self.rows: list[tuple[str, list[str]]] = []
        at = 0
        for row in range(rows):
            seed = bits[at]
            at += 1
            sizes = [block] * (letters if row else first)
            for i in range(min(singles, len(sizes))):
                sizes[i] = 1
            singles -= min(singles, len(sizes))
            cuts = list(accumulate(sizes, initial=at))
            self.rows.append((seed, [bits[i:j] for i, j in pairwise(cuts)]))
            at = cuts[-1]
        self.blocks = sorted(
            {cut for _, row in self.rows for cut in row if len(cut) > 1}
        )
        self.frame = _frame(tuple(used), ports, len(self.blocks), room, queued=queued)

    def bounds(self) -> tuple[int, int]:
        """Return the drawing's height and width."""
        longest = max(len(letters) for _, letters in self.rows)
        return _bounds(
            self.frame,
            len(self.rows),
            longest,
            len(self.blocks),
            max(map(len, self.blocks), default=0),
        )

    def render(self) -> str:
        """Draw the definitions, then the selection."""
        feed, *rest = self.frame[1]
        # The body's one input is the first row's leading bit.
        return "\n".join([*self.definitions(), self.source + feed, *rest])

    @property
    def source(self) -> str:
        """The constant feeding the table function's first row."""
        return "(-" if self.rows[0][0] == "0" else ")-"

    def definitions(self) -> list[str]:
        """Draw the letters, the table function and the halvings."""
        names = _names()
        letter = {bit: next(names) for bit in "01"}
        letter |= {bits: next(names) for bits in self.blocks}

        def run(word: Iterable[str]) -> str:
            return "".join(letter[bits] + "-" for bits in word) + ":"

        source = {"0": "(-", "1": ")-"}
        out = [
            *_define(letter["0"], "-n-:", "(-:"),
            *_define(letter["1"], "-n-:", ")-:"),
        ]
        for bits in self.blocks:
            out += _define(letter[bits], "-n-" + run(bits))
        seeds = ["-", *(source[seed] for seed, _ in self.rows[1:])]
        out += _define(
            next(names),
            *(seed + run(row) for seed, (_, row) in zip(seeds, self.rows, strict=True)),
        )
        return [*out, *self.frame[0]]


type _Frame = tuple[tuple[str, ...], tuple[str, ...]]


def _frame(
    used: tuple[int, ...], ports: int, blocks: int, room: int, *, queued: bool
) -> _Frame:
    """Return the reading functions, and the selection less its source."""
    if queued:
        first = 2 + blocks
        chosen = islice(_names(), first, first + queue_names(len(used)))
        return queue_frame(tuple(chosen), used, ports, room)
    names = list(islice(_names(), 2 + blocks, 3 + blocks + len(used)))
    lookup, *halvings = names
    functions = _define(halvings[0], "    .~.-:", "-2-<  |", "    \\ .", "-----A")
    for level in range(1, len(used)):
        functions += _halving(halvings[level], halvings[level - 1], 1 << level)
    feed = lookup + ("." if used[0] == 0 else "-.")  # the same extra dash
    selection = _selection(halvings[::-1], used, ports, 1 + len(feed), room)
    return tuple(functions), (feed, *selection)


def _bounds(
    frame: _Frame, rows: int, longest: int, blocks: int, block: int
) -> tuple[int, int]:
    functions, selection = frame
    width = max(
        4,
        2 * longest + 3,
        2 * block + 4 if blocks else 0,
        2 + len(selection[0]),
        *map(len, functions),
        *map(len, selection[1:]),
    )
    # Two four-row bit functions, three rows a block, and the table's braces.
    return 10 + 3 * blocks + rows + len(functions) + len(selection), width


@cache
def worst_bounds(
    inputs: int, ports: int, block: int, room: int, *, queued: bool = False
) -> tuple[int, int]:
    """Bounds for a table over the last ``inputs`` ports that uses every block."""
    letters = (room - 3) // 2
    size = (1 << inputs) + 4 * queued
    rows, singles, first = _row_lengths(size, block, letters)
    cuts = first + (rows - 1) * letters - singles if block > 1 else 0
    blocks = min(cuts, 1 << block)
    used = tuple(range(ports - inputs, ports))
    return _bounds(
        _frame(used, ports, blocks, room, queued=queued),
        rows,
        letters if rows > 1 else first,
        blocks,
        block,
    )


@cache
def best_room(inputs: int, ports: int, block: int, *, queued: bool = False) -> int:
    """Return the width whose worst table has the least area."""
    functions, _ = _frame(
        tuple(range(inputs)), inputs, 1 << block, 1 << 30, queued=queued
    )
    least = max(*map(len, functions), 2 * block + 4)
    return min(
        range(least, least + 2 * inputs + 8),
        key=lambda room: prod(worst_bounds(inputs, ports, block, room, queued=queued)),
    )


def folded_tables(
    table: str, used: Sequence[int], ports: int, *, room: int | None = None
) -> list[FoldedTable]:
    """Return the queue at each block length, ``room`` columns wide or cheapest."""
    if len(used) < QUEUE_INPUTS:
        return []
    return [
        FoldedTable(table, used, ports, block, room, queued=True)
        for block in range(1, min(MAX_BLOCK, len(used)) + 1)
    ]
