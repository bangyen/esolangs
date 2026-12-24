"""Two lookups, one under the other, joined by one gate.

Where the leading inputs leave only two tables ``g(x)`` picks between and they
are complements or one is constant, the table is ``g(x) op h(y)``: two lookups
of 2^(n/2) entries for one of 2^n.  ``g``'s wire leaves its last port's row,
runs down the right of ``h``'s drawing, and meets ``h``'s at the gate.
"""

from __future__ import annotations

from itertools import islice, product
from typing import TYPE_CHECKING

from esolangs.generation.projection import essential_inputs, read_at, split_tables
from esolangs.languages.circuit_diagram.generator.folded_table import (
    _LETTERS,
    FoldedTable,
    _define,
    _halving,
    _names,
    _selection,
    best_room,
    folded_tables,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Sequence

_FLIP = str.maketrans("01", "10")


def _operands(bit: str, rest: str) -> tuple[str, str, str] | None:
    """Return ``g``, ``h`` and the gate giving the table, or None."""
    half = len(rest) // 2
    zero, one = rest[:half], rest[half:]
    if one == zero.translate(_FLIP):
        return bit, zero, "x"
    other = bit.translate(_FLIP)
    cases = (
        (zero == "0" * half, bit, one, "a"),
        (one == "1" * half, bit, zero, "o"),
        (zero == "1" * half, other, one, "o"),
        (one == "0" * half, other, zero, "a"),
    )
    return next(((g, h, gate) for found, g, h, gate in cases if found), None)


def _drawing(
    first: tuple[FoldedTable, Sequence[int], int, int],
    second: tuple[FoldedTable, Sequence[int], int, int],
    gate: str,
) -> list[str] | None:
    """Draw two lookups, each with its used ports, port count and block.

    Both share the letters and the halvings.  None past the one-letter names,
    which a row of the table function is measured in.
    """
    blocks = sorted({*first[0].blocks, *second[0].blocks})
    levels = max(len(first[1]), len(second[1]))
    count = 4 + len(blocks) + levels
    if count > len(_LETTERS):
        return None
    names = list(islice(_names(), count))
    letter = dict(zip(["0", "1", *blocks], names, strict=False))
    tables = names[len(letter) : len(letter) + 2]
    halvings = names[len(letter) + 2 :]

    def run(word: Iterable[str]) -> str:
        return "".join(letter[bits] + "-" for bits in word) + ":"

    source = {"0": "(-", "1": ")-"}
    lines = [
        *_define(letter["0"], "-n-:", "(-:"),
        *_define(letter["1"], "-n-:", ")-:"),
    ]
    for bits in blocks:
        lines += _define(letter[bits], "-n-" + run(bits))
    for table, lookup in zip(tables, (first[0], second[0]), strict=True):
        seeds = ["-", *(source[seed] for seed, _ in lookup.rows[1:])]
        body = zip(seeds, lookup.rows, strict=True)
        lines += _define(table, *(seed + run(word) for seed, (_, word) in body))
    lines += _define(halvings[0], "    .~.-:", "-2-<  |", "    \\ .", "-----A")
    for level in range(1, levels):
        lines += _halving(halvings[level], halvings[level - 1], 1 << level)
    ends = []
    for name, (lookup, used, ports, block) in zip(tables, (first, second), strict=True):
        room = best_room(len(used), ports, block)
        feed = name + ("." if used[0] == 0 else "-.")
        rows = _selection(halvings[: len(used)][::-1], used, ports, 1 + len(feed), room)
        lines.append(lookup.source + feed)
        last = max(at for at, row in enumerate(rows) if row.endswith(":"))
        ends.append(len(lines) + last)
        # A blank row: the next lookup's corners stay off this one's gates.
        lines += [*rows, ""]
    return _joined(lines, ends[0], ends[1], gate)


def _joined(lines: list[str], upper: int, lower: int, gate: str) -> list[str]:
    """Run the outputs of rows ``upper`` and ``lower`` into ``gate``."""
    # The corner joins all eight neighbours, so it takes a clear column.
    end = len(lines[lower]) + 1
    while any(lines[row][end - 1 : end + 2].strip() for row in (lower - 1, lower + 1)):
        end += 1
    column = max(end + 1, *map(len, lines)) + 1

    def put(row: int, at: int, text: str) -> None:
        line = lines[row].ljust(at)
        lines[row] = line[:at] + text + line[at + len(text) :]

    wire = lines[upper].removesuffix(":")
    lines[upper] = wire.ljust(column, "-") + "."
    for row in range(upper + 1, lower - 1):
        put(row, column, "|")
    put(lower - 1, column, ".")
    lines[lower] = lines[lower].removesuffix(":").ljust(end, "-") + "."
    put(lower, column + 1, gate + "-:")
    below = lines[lower + 1].ljust(end)
    lines[lower + 1] = below[:end] + "." + "-" * (column - end - 1) + "."
    return lines


class SplitTable:
    """One drawing of two lookups and the gate over them."""

    prefix = ""

    def __init__(self, text: list[str]) -> None:
        """Keep the drawn rows."""
        self.text = text

    def bounds(self) -> tuple[int, int]:
        """Return the drawing's height and width."""
        return len(self.text), max(map(len, self.text))

    def render(self) -> str:
        """Return the drawing."""
        return "\n".join(self.text)


def split_circuits(table: str, used: Sequence[int], ports: int) -> Iterator[SplitTable]:
    """Yield the least-area pair of lookups for each split that has a gate.

    ``table`` is over the ``used`` ports.
    """
    for m, bit, rest in split_tables(table, len(used)):
        if (operands := _operands(bit, rest)) is None:
            continue
        g, h, gate = operands
        cut = used[m - 1] + 1
        sides = []
        for operand, at, size in (
            (g, used[:m], cut),
            (h, [port - cut for port in used[m:]], ports - cut),
        ):
            width = len(operand).bit_length() - 1
            kept = essential_inputs(operand, width)
            own = [at[i] for i in kept]
            lookups = folded_tables(read_at(operand, kept, width), own, size)
            sides.append(
                [(found, own, size, block) for block, found in enumerate(lookups, 1)]
            )
        drawn = [
            SplitTable(text)
            for first, second in product(*sides)
            if (text := _drawing(first, second, gate)) is not None
        ]
        if drawn:
            yield min(drawn, key=lambda d: d.bounds()[0] * d.bounds()[1])
