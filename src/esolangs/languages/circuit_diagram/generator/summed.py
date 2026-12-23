"""A table of a weighted sum of its inputs drawn as adders into one wire.

An input adds its weight to a wire modulo a power of two.  Adding a set bit
at position ``t`` is a counter whose low half is the same function one size
down, or its high half alone; the carry is one AND of the bit and the low
half's bits from ``t`` up, each split off by its own function.  Other
weights call one function a set bit.  An input of negative weight goes
through a NOT and adds the opposite, which only moves the sums' origin.

The origin is free: the wire may start at 0 or, all ones, at -1, and the
sums may run either way.  The bits the answer still reads then decide the
end: one bit is the answer (a comparison is its top bit), a single odd sum
of all zeros or all ones is one gate over the wire (an equality), and
otherwise the bits read halve a table with the lookup's own functions.
"""

from __future__ import annotations

from itertools import islice
from typing import TYPE_CHECKING, NamedTuple

from esolangs.generation.projection import essential_inputs, read_at
from esolangs.languages.circuit_diagram.generator.counted import (
    _answer,
    _Canvas,
    _increment,
    _staircase,
    _steer,
    _upper,
)
from esolangs.languages.circuit_diagram.generator.folded_table import (
    MAX_BLOCK,
    FoldedTable,
    _define,
    _names,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from esolangs.generation.projection import SignedSum


class _Adders:
    """The functions adding one bit at a position of a wire, defined once each."""

    def __init__(self, spare: Iterator[str], lines: list[str]) -> None:
        self.spare = spare
        self.lines = lines
        self.made: dict[tuple[str, int, int], str] = {}

    def add(self, size: int, at: int) -> str:
        """Name the function adding ``2 ** at`` to ``size`` bits."""
        if size == 1:
            return "x"
        key = ("add", size, at)
        if key not in self.made:
            high, low = size // 2, size - size // 2
            if at >= low:
                inner = self.add(high, at - low)
                name = next(self.spare)
                self.lines += _steer(name, inner, size, upper=True)
            else:
                halves = self.add(high, 0), self.add(low, at)
                carry = self.carry(low, at)
                name = next(self.spare)
                self.lines += _increment(name, *halves, size, carry)
            self.made[key] = name
        return self.made[key]

    def carry(self, size: int, at: int) -> str:
        """Name the AND of a bit and the bits of ``size`` from ``at`` up."""
        if at == 0:
            return "a"
        key = ("carry", size, at)
        if key not in self.made:
            low = size - size // 2
            inner = self.carry(size // 2 if at >= low else low, at - low * (at >= low))
            name = next(self.spare)
            self.lines += _carry(name, inner, size, upper=at >= low)
            self.made[key] = name
        return self.made[key]

    def weigh(self, size: int, weight: int) -> str:
        """Name the function adding ``weight``: one call a set bit."""
        calls = [self.add(size, at) for at in range(size) if weight >> at & 1]
        if len(calls) == 1:
            return calls[0]
        key = ("weigh", size, weight)
        if key not in self.made:
            self.made[key] = next(self.spare)
            feed = f"-{size}-"
            column = max(4, len(feed) + 1) + 1
            body = [feed.ljust(column - 1, "-") + "."]
            for call in calls:
                # The bit's column of corners taps it once a call.
                lead = "-." if call is calls[0] else " ."
                body.append(lead.ljust(column, "-") + call + ".")
                column += len(call) + 1
            body[-1] = body[-1][:-1] + "-:"
            self.lines += _define(self.made[key], *body)
        return self.made[key]


def _carry(name: str, inner: str, size: int, *, upper: bool) -> list[str]:
    """Define the AND of a bit, the top input, and part of a wire of ``size``.

    ``upper`` hands the high half to ``inner``; otherwise the low half goes
    there and the whole high half joins its answer.
    """
    feed = f"-{size}-<"
    left = len(feed)
    label = _upper(size // 2)
    canvas = _Canvas()
    canvas.put(2, 0, feed)
    canvas.put(1, left, label)
    canvas.put(3, left, ".")
    if upper:
        call = left + max(3, len(label))
        canvas.put(0, call - 1, ".")
        canvas.run(0, 0, call - 1)
        canvas.put(1, call, inner + "-:")
        canvas.run(1, left, call)
        return _define(name, *canvas.lines())
    down = left + max(2, len(label))
    end = down + 1 + len(inner)
    canvas.put(0, down, ".")
    canvas.run(0, 0, down)
    canvas.put(1, down, "=")
    canvas.put(1, end + 1, "a-:")
    canvas.run(1, left, end + 1)
    canvas.put(2, down, ".")
    canvas.put(2, end, "/")
    canvas.put(3, down + 1, inner)
    canvas.run(3, left, down + 1)
    return _define(name, *canvas.lines())


def _pick(name: str, size: int, at: int, *, negated: bool) -> list[str]:
    """Define bit ``at``, from the most significant, of a wire of ``size``."""
    canvas = _Canvas()
    row = column = 0
    feed = f"-{size}-<"
    while size > 1:
        canvas.put(row, column, feed)
        column += len(feed)
        half = size // 2
        step = -1 if at < half else 1
        canvas.put(row - step, column, "." if at < half else _upper(half))
        row += step
        size, at = (half, at) if at < half else (size - half, at - half)
        feed = f".-{size}-<"
    canvas.put(row, column, ".-~-:" if negated else ".-:")
    return _define(name, *canvas.lines())


def _whole(name: str, gate: str, size: int) -> list[str]:
    """Define one ``gate`` over every bit of a wire of ``size``."""
    feed = f"-{size}-<"
    left = len(feed)
    label = _upper(size // 2)
    call = left + max(4, len(label))
    canvas = _Canvas()
    canvas.put(0, left, label)
    canvas.put(0, call, gate + "-:")
    canvas.run(0, left, call)
    canvas.put(1, 0, feed)
    canvas.put(1, call - 1, "/")
    canvas.put(2, left, ".")
    canvas.put(2, call - 2, ".")
    canvas.run(2, left, call - 2)
    return _define(name, *canvas.lines())


#: The gate for one odd entry: its bit, and whether its address is all ones.
_ODD_GATES = {("1", True): "a", ("0", True): "A", ("0", False): "o", ("1", False): "O"}


class _Plan(NamedTuple):
    """How the sums sit on the wire, and what the answer draws."""

    cost: tuple[int, ...]
    size: int
    table: str
    read: list[int]
    gate: str | None
    negated: list[bool]
    ones: bool


def _plans(summed: SignedSum) -> list[_Plan]:
    """Return the sums' directions and origins with the simplest answer."""
    plans = []
    top = len(summed.outputs) - 1
    for backwards in (False, True):
        outputs = summed.outputs[::-1] if backwards else summed.outputs
        negated = [(weight < 0) != backwards for weight in summed.weights]
        for ones in (False, True):
            # Two bits at least: a sum modulo 2 is an XOR, drawn without a wire.
            for size in range(2, top.bit_length() + 1):
                cells: dict[int, str] = {}
                if any(
                    cells.setdefault((at - ones) % (1 << size), bit) != bit
                    for at, bit in enumerate(outputs)
                ):
                    continue
                for fill in "01":
                    table = "".join(cells.get(at, fill) for at in range(1 << size))
                    read = essential_inputs(table, size)
                    odd = min("01", key=table.count)
                    gate = None
                    if table.count(odd) == 1 and odd in (table[0], table[-1]):
                        gate = _ODD_GATES[odd, table[-1] == odd]
                    if len(read) == 1:
                        gate = None
                    end = 0 if len(read) == 1 else 1 if gate else 2
                    cost = (end, len(read), size)
                    plans.append(_Plan(cost, size, table, read, gate, negated, ones))
                break
    least = min(plan.cost for plan in plans)
    return [plan for plan in plans if plan.cost == least]


def _drawings(
    plan: _Plan, weights: Sequence[int], used: Sequence[int], ports: int
) -> Iterator[tuple[tuple[int, int], list[str]]]:
    """Yield a plan's drawings with their sizes, one a block length looked up."""
    size, read = plan.size, plan.read
    looks_up = len(read) > 1 and plan.gate is None
    kept = read_at(plan.table, read, size)
    negated = {port for port, no in zip(used, plan.negated, strict=True) if no}
    for block in range(1, min(MAX_BLOCK, len(read)) + 1) if looks_up else (0,):
        lines: list[str] = []
        taken = 0
        if looks_up:
            lookup = FoldedTable(kept, range(len(read)), len(read), block)
            taken = 3 + len(lookup.blocks) + len(read)
            function, *halvings = islice(_names(), taken - len(read) - 1, taken)
            lines += lookup.definitions()
        spare = islice(_names(), taken, None)
        adders = _Adders(spare, lines)
        names = [adders.weigh(size, abs(w) % (1 << size)) for w in weights]
        final = next(spare)
        if looks_up:
            source = lookup.source + function
            lines += _answer(final, source, halvings[::-1], size, 1, read)
        elif plan.gate is None:
            lines += _pick(final, size, read[0], negated=plan.table[0] == "1")
        else:
            lines += _whole(final, plan.gate, size)
        source = f"{')' if plan.ones else '('}-{size}-"
        yield _staircase(lines, source, names, final, used, ports, negated)


class SummedTable:
    """One adder drawing of a table that reads only a weighted sum."""

    prefix = ""

    def __init__(self, summed: SignedSum, used: Sequence[int], ports: int) -> None:
        """Draw the answers by the sum of the set ``used`` ports' weights."""
        drawings = [
            drawn
            for plan in _plans(summed)
            for drawn in _drawings(plan, summed.weights, used, ports)
        ]
        self.text = min(drawings, key=lambda drawing: drawing[0])[1]

    def bounds(self) -> tuple[int, int]:
        """Return the drawing's height and width."""
        return len(self.text), max(map(len, self.text))

    def render(self) -> str:
        """Return the drawing."""
        return "\n".join(self.text)
