"""A table of interchangeable inputs drawn as counters: counts look the answer up.

A gate takes wires of any width and answers for all their bits at once, so a
carry is one AND over the bit and the low half of the count.  A counter
splits its count, increments the low half, carries into the high half's
increment and joins the two; one bit is an XOR.  Each class of
interchangeable inputs counts in its own field of one wire, the fields
equally wide and a power of two in number: a class's ports call a function
that splits the wire down to its field and joins it back.  Each essential
port calls its class's function down the lookup's staircase.  The answer
then splits the wire into fields and each field into bits, which halve a
table indexed by the counts with the lookup's own functions.

Counts run most significant bit first: a call takes the wire from its
upper left and the port from its left, in the body's row order.
"""

from __future__ import annotations

from itertools import islice, product
from typing import TYPE_CHECKING

from esolangs.languages.circuit_diagram.generator.folded_table import (
    MAX_BLOCK,
    FoldedTable,
    _define,
    _names,
    _selection,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence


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


def _upper(size: int) -> str:
    """Label a split's upper half: the interpreter needs it before the split."""
    return f".-{size}-" if size > 1 else "."


def _increment(name: str, high: str, low: str, size: int) -> list[str]:
    """Define the counter of ``size`` bits from its halves' counters.

    The low half meets the bit twice, at its own call and at the carry's
    AND below, so it crosses the bit's row; the carry crosses the low
    call's output on its way up to the high call.
    """
    feed = f"-{size}-<"
    left = len(feed)
    call = left + 3
    carry = call + len(low) + 1
    join = carry + 1 + len(high)
    canvas = _Canvas()
    canvas.put(1, 0, feed)
    canvas.put(0, left, _upper(size // 2))
    canvas.put(0, carry + 1, high)
    canvas.put(0, join, ".")
    canvas.put(1, carry, ".")
    canvas.put(1, join + 1, ">-:")
    canvas.put(2, left, ".")
    canvas.put(2, call, low)
    canvas.put(2, carry, "=")
    canvas.put(2, join, ".")
    canvas.put(3, left, "=-.")
    canvas.put(3, carry, "|")
    canvas.put(4, left, ".--a")
    canvas.put(4, carry, ".")
    canvas.run(0, left, carry + 1)
    canvas.run(2, left, join)
    canvas.run(3, 0, left)
    canvas.run(4, left, carry)
    return _define(name, *canvas.lines())


def _steer(name: str, inner: str, size: int, *, upper: bool) -> list[str]:
    """Define ``inner`` applied to one half of a wire of ``size`` bits."""
    feed = f"-{size}-<"
    left = len(feed)
    label = _upper(size // 2)
    call = left + max(3, len(label) + 1)
    join = call + len(inner)
    canvas = _Canvas()
    canvas.put(1, 0, feed)
    canvas.put(0, left, label)
    canvas.put(0, join, ".")
    canvas.put(2, left, ".")
    canvas.put(2, join, ".")
    canvas.put(1, join + 1, ">-:")
    if upper:
        # The bit rises through the lower half's row, as in a halving.
        canvas.put(0, call, inner)
        canvas.put(1, call - 1, "/")
        canvas.put(2, call - 2, "=")
        canvas.put(3, call - 3, ".")
        canvas.run(3, 0, call - 3)
    else:
        canvas.put(2, call, inner)
        canvas.put(3, call - 1, ".")
        canvas.run(3, 0, call - 1)
    canvas.run(0, left, join)
    canvas.run(2, left, join)
    return _define(name, *canvas.lines())


def _answer(
    name: str, feed: str, gates: Sequence[str], size: int, unit: int, first: int
) -> list[str]:
    """Define the table passed down ``gates``, one per leaf from ``first``.

    A split tree cuts a wire of ``size`` into leaves of ``unit``, leaf ``i``
    on row ``2 * i``.  ``feed`` is the table's source, or its input row above
    the wire's.  Between two gates the table runs along the odd row, back to
    the left where it can, so the staircase stays two or three columns wide.
    """
    canvas = _Canvas()
    label = _upper(unit)
    leaves: list[int] = []

    def row_of(count: int, top: int) -> int:
        """The row a node of ``count`` leaves from row ``top`` splits on."""
        return top + 2 * (count // 2) - 1 if count > 1 else top

    def split(count: int, top: int, col: int) -> None:
        row = row_of(count, top)
        if count == 1:
            canvas.put(row, col, label)
            leaves.append(col)
            return
        feed = f"-{count * unit}-<" if col == 0 else f".-{count * unit}-<"
        canvas.put(row, col, feed)
        at = col + len(feed)
        half = count // 2
        for sign, part, start in ((-1, half, top), (1, count - half, top + 2 * half)):
            child = row_of(part, start)
            canvas.put(row + sign, at, ".")
            for step in range(row + 2 * sign, child, sign):
                canvas.put(step, at, "|")
            split(part, start, at)

    split(size // unit, 0, 0)
    # A corner next to a leaf's joins it; a gate waits for the leaf's label.
    clear = [leaf + max(2, len(label) - 1) for leaf in leaves]
    last = first + len(gates) - 1

    def place(at: int, corner: int) -> int:
        """Move gate ``at``'s input corner right until its output is clear."""
        reach = 1 + len(gates[at - first])
        while at < last and abs(corner + reach - leaves[at + 1]) < 2:
            corner += 1
        return corner

    corner = place(first, max(clear[first], len(feed)))
    canvas.put(-1, 0, feed)
    canvas.run(-1, 0, corner)
    for row in range(2 * first - 1):
        canvas.put(row, corner, "|")
    canvas.put(-1, corner, ".")
    canvas.put(2 * first - 1, corner, ".")
    for at, call in enumerate(gates, first):
        gate = corner + 1
        end = gate + len(call)
        canvas.run(2 * at, leaves[at], gate)
        canvas.put(2 * at, gate, call)
        if at == last:
            canvas.put(2 * at, end, "-:")
            break
        corner = place(at + 1, max(clear[at], clear[at + 1]))
        if corner == gate - 1:
            # Below and left of its own gate it would be an input.
            corner = place(at + 1, gate)
        canvas.put(2 * at + 1, end, ".")
        canvas.put(2 * at + 1, corner, ".")
        canvas.run(2 * at + 1, min(corner, end), max(corner, end))
    return _define(name, *canvas.lines())


def _counter(
    size: int, made: dict[int, str], spare: Iterator[str], lines: list[str]
) -> str:
    """Name the counter of ``size`` bits, defining its halves' first."""
    if size not in made:
        high = _counter(size // 2, made, spare, lines)
        low = _counter(size - size // 2, made, spare, lines)
        made[size] = next(spare)
        lines += _increment(made[size], high, low, size)
    return made[size]


def address_bits(weights: Sequence[int]) -> int:
    """Return the bits that hold every class's count."""
    return sum(list(weights).count(weight).bit_length() for weight in set(weights))


class CountedTable:
    """One counter drawing of a table that reads only its classes' counts."""

    prefix = ""

    def __init__(
        self, outputs: str, weights: Sequence[int], used: Sequence[int], ports: int
    ) -> None:
        """Draw ``outputs`` by the sum of the set ``used`` ports' ``weights``.

        Ports of one weight are a class; a weight is the product of the
        lighter classes' sizes plus one.
        """
        classes = sorted(set(weights), reverse=True)
        sizes = [list(weights).count(weight) for weight in classes]
        bits = [size.bit_length() for size in sizes]
        field = max(bits)
        fields = 1 << (len(classes) - 1).bit_length()
        address = sum(bits)
        table = "".join(
            outputs[sum(map(int.__mul__, counts, classes))]
            if all(map(int.__le__, counts, sizes))
            else "0"
            for counts in product(*(range(1 << width) for width in bits))
        )
        self.text: list[str] = []
        best: tuple[int, int] | None = None
        for block in range(1, min(MAX_BLOCK, address) + 1):
            lookup = FoldedTable(table, range(address), address, block)
            taken = 3 + len(lookup.blocks) + address
            function, *halvings = islice(_names(), taken - address - 1, taken)
            spare = islice(_names(), taken, None)
            lines = lookup.definitions()
            counters = {1: "x"}
            steered: dict[tuple[str, int, bool], str] = {}
            calls = {}
            for index, weight in enumerate(classes):
                calls[weight] = self._steered(
                    lines,
                    spare,
                    steered,
                    _counter(field, counters, spare, lines),
                    field,
                    fields,
                    index,
                )
            halvings.reverse()
            source = lookup.source + function
            if fields == 1:
                final = next(spare)
                lines += _answer(final, source, halvings, field, 1, 0)
            else:
                steps = []
                left = address
                for width in bits:
                    steps.append(next(spare))
                    gates, halvings = halvings[:width], halvings[width:]
                    lines += _answer(
                        steps[-1], f"-{1 << left}-", gates, field, 1, field - width
                    )
                    left -= width
                final = next(spare)
                lines += _answer(final, source, steps, fields * field, field, 0)
            feed = f"{fields * field}-" + ("." if used[0] == 0 else "-.")
            names = [calls[weight] for weight in weights]
            least = max(map(len, lines))
            for room in range(least, least + 2 * len(used) + 8):
                rows = _selection(names, used, ports, 1 + len(feed), room)
                # The last used port's row ends at an output; the answer goes
                # before it.  Ignored ports below it keep their bare rows.
                last = max(at for at, row in enumerate(rows) if row.endswith(":"))
                rows[last] = rows[last][:-1] + final + "-:"
                drawn = [*lines, "(-" + feed, *rows]
                size = (len(drawn) * max(map(len, drawn)), sum(map(len, drawn)))
                if best is None or size < best:
                    best, self.text = size, drawn

    @staticmethod
    def _steered(
        lines: list[str],
        spare: Iterator[str],
        made: dict[tuple[str, int, bool], str],
        counter: str,
        field: int,
        fields: int,
        index: int,
    ) -> str:
        """Name field ``index``'s increment, defining the halves it steers by."""
        call, size = counter, field
        while size < fields * field:
            size *= 2
            key = (call, size, index % 2 == 0)
            if key not in made:
                made[key] = next(spare)
                lines += _steer(made[key], call, size, upper=key[2])
            call, index = made[key], index // 2
        return call

    def bounds(self) -> tuple[int, int]:
        """Return the drawing's height and width."""
        return len(self.text), max(map(len, self.text))

    def render(self) -> str:
        """Return the drawing."""
        return "\n".join(self.text)
