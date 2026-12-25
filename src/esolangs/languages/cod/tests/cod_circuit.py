"""Monotone circuits drawn as COD programs, for docs/proofs/halting-cost.md#cod.

A wire is one cod, early for a 1 and ``2 * UNIT`` ticks late for a 0.  A gate is a
race of its two wires to read: the first reader gets 3 and the second 1, and a cod
then waits 3 or 1 times ``UNIT``.  Leaving, the cod of the first wire is their OR
and that of the second their AND.  Copies spread along a comb, each through a box
that delays it to its next race.  Tracks run under the gates, later sources
higher, so a wire only crosses a track on its way up, at a gadget of two ``+``.
"""

from __future__ import annotations

import functools
import itertools
from collections.abc import Sequence

from esolangs.languages.cod.interpreter import _advance, _Cod, _Image, _parse
from esolangs.languages.cod.tests.cod_compiler import (
    Cells,
    down,
    readers,
    right,
    shuttle,
)

#: An AND or an OR of two earlier wires.
type Gate = tuple[str, int, int]


FIRST, SECOND = 3, 1  # what the first and the second reader of a race get
DEPTH = 2  # of the shuttle after a read
UNIT = 2 * DEPTH + 2  # a shuttle's ticks each way, and the gap between offsets
COMB = 4  # the row copies spread along
#: Where each role reads, after the race begins.
OFFSET = {"a": 0, "b": UNIT}


def _steps(image: _Image, cod: _Cod, target: tuple[int, int]) -> int:
    """Return the ticks until a cod descended from ``cod`` lands on ``target``."""
    state: tuple[_Cod, ...] = (cod,)
    for tick in range(1, 10**6):
        state, out = _advance(state, image, [0] * readers(state, image))
        assert not out
        assert state, "every cod died"
        if any(c[:2] == target for c in state):
            return tick
    raise AssertionError("no cod arrives")


def _draw(cells: Cells) -> str:
    high = max(r for r, _ in cells) + 2
    wide = max(c for _, c in cells) + 1
    return "\n".join(
        "".join(cells.get((r, c), "~") for c in range(wide)) for r in range(high)
    )


class _Layout:
    """Where everything goes for ``n`` inputs and ``gates``; boxes are drawn later.

    Band ``w`` is the source of wire ``w``: ``0 .. n - 1`` the inputs, ``n`` a 1 for
    the last race, ``n + 1 + k`` gate ``k``.  Band ``last`` is the last race.
    """

    def __init__(self, n: int, gates: Sequence[Gate], depth: int, top: int) -> None:
        self.n, self.depth, self.top = n, depth, top
        self.last = n + 1 + len(gates)
        own = [w if w < n else w + 1 for _, *ws in gates for w in ws]
        self.races = [
            (n + 1 + k, (own[2 * k], own[2 * k + 1]), "b" if kind == "and" else "a")
            for k, (kind, _, _) in enumerate(gates)
        ]
        self.races.append((self.last, (n + len(gates), n), "a"))
        self.boxes: dict[int, list[tuple[int, str]]] = {}
        for band, wires, _ in self.races:
            for w, role in zip(wires, "ab", strict=True):
                self.boxes.setdefault(w, []).append((band, role))
        pairs = sum(map(len, self.boxes.values()))
        self.cells: Cells = {}
        self.start: dict[int, int] = {}
        self.col: dict[int, list[int]] = {}
        self.climb: dict[tuple[int, str], int] = {}
        self.read: dict[int, int] = {}
        x = 2
        for band in range(self.last + 1):
            if band <= n:
                x += x % 2  # Every cod starts on a column of one parity.
                self.cells[COMB, x] = ">"
                self.start[band] = x
                first = x + 2
            else:
                first = self._race(band, x + 4, pairs)
                if band == self.last:
                    break
            cols = [first + 6 * k for k in range(len(self.boxes.get(band, [])))]
            self.col[band] = cols
            if cols:
                right(self.cells, COMB, first - 1, " " * (cols[-1] - first + 2))
                self.cells |= {(COMB, c): "+" for c in cols[:-1]}
            else:
                self.cells[COMB, first - 1] = "-"
            x = (cols[-1] if cols else first) + 9
        # Later sources higher, and within one the rightmost box highest.
        order = sorted(
            ((w, k) for w, bs in self.boxes.items() for k in range(len(bs))),
            reverse=True,
        )
        floor = top + depth + 5
        self.span = {
            (w, k): (self.col[w][k] + 4, self.climb[self.boxes[w][k]], floor + 4 * s)
            for s, (w, k) in enumerate(order)
        }

    def _race(self, band: int, xn: int, pairs: int) -> int:
        """Draw a race's two reads; return the column of its first box."""
        # Far enough apart that a track to xu passes xn long before xn's cod.
        xu = xn + 4 * pairs + 8 * DEPTH + 30
        used = next(u for b, _, u in self.races if b == band)
        self.climb[band, "b" if used == "a" else "a"] = xn
        self.climb[band, used] = xu
        self.read[band] = xu + 1
        for c in (xn, xu):
            right(self.cells, 2, c, "   ")
            down(self.cells, 0, c + 1, "...")
        self.cells[3, xn + 2] = "-"
        if band == self.last:
            # A 3 (the output was early) swims off the right edge; a 1 dies.
            down(self.cells, 3, xu + 2, "(<")
            right(self.cells, 5, xu + 2, " " * 7)
            return 0
        down(self.cells, 3, xu + 2, "   ")
        shuttle(self.cells, 6, xu + 2, "<(", DEPTH)
        down(self.cells, COMB, xu + 4, "  ")
        right(self.cells, COMB, xu + 5, " ")
        return xu + 6

    def draw(self, plan: dict[tuple[int, str], tuple[int, int]]) -> str:
        """Return the program, each box adding to its value and turning as planned."""
        cells = dict(self.cells)
        top, depth = self.top, self.depth
        for (w, k), (a, b, row) in self.span.items():
            value, turn = plan.get(self.boxes[w][k], (1, top - 1))
            c = self.col[w][k]
            down(cells, COMB + 1, c, (")" * value).ljust(top - COMB - 1))
            shuttle(cells, top, c, "<(", depth)
            down(cells, turn, c + 2, " " * (top - turn))
            right(cells, turn, c + 2, "   ")
            down(cells, turn, c + 4, " " * (row - turn + 1))
            right(cells, row, a, " " * (b - a + 1))
        for _, b, row in self.span.values():
            down(cells, 2, b, " " * (row - 2))
            cells[row - 1, b] = ")"
        for _, b, row in self.span.values():
            for a2, b2, r in self.span.values():
                if r < row and a2 < b < b2:
                    # Track (value 0) east, wire (value 1) north: each ``+`` makes a
                    # copy the wrong way, which the ``<`` beside it removes.
                    assert a2 < b - 3
                    assert b + 5 < b2
                    right(cells, r, b - 3, ")<(+ +(<)")
                    cells[r + 1, b] = cells[r - 1, b + 2] = "<"
                    right(cells, r - 2, b, "   ")
                    del cells[r - 1, b]
        return _draw(cells)


@functools.cache
def _timed(
    n: int, gates: tuple[Gate, ...]
) -> tuple[_Layout, dict[tuple[int, str], int], int]:
    """Return the layout, each box's extra delay, and the period of a box."""
    depth = 4
    while True:
        period = 2 * depth + 2
        top = period + 8
        layout = _Layout(n, gates, depth, top)
        extra = _schedule(layout)
        # A box takes (value - 1) * period + 2 * (top - 1 - turn) more.
        if max(extra.values()) + 2 * UNIT <= (top - COMB - 3) * period:
            return layout, extra, period
        depth += 2


def _schedule(lay: _Layout) -> dict[tuple[int, str], int]:
    """Return how much each box must add, for inputs of 1.

    Race ``j`` reads at ``begin + j * wait``: a formula, not a search.
    """
    image = _parse(lay.draw({}))
    n = lay.n
    used = {band: u for band, _, u in lay.races}
    # From a read (or a start) to the comb cell, then from there to the dot.
    comb: dict[tuple[int, int], int] = {}
    trip: dict[tuple[int, str], tuple[int, int, int]] = {}
    for w, boxes in lay.boxes.items():
        for k, (band, role) in enumerate(boxes):
            target = (COMB, lay.col[w][k])
            if w <= n:
                begun: _Cod = (COMB, lay.start[w], "E", 0)
                comb[w, k] = _steps(image, begun, target)
            else:
                # The early cod: a 1 read first, or a 1 read second at UNIT.
                first: _Cod = (2, lay.read[w], "E", FIRST)
                second: _Cod = (2, lay.read[w], "E", SECOND)
                early, late = (first, second) if used[w] == "a" else (second, first)
                comb[w, k] = OFFSET[used[w]] + _steps(image, early, target)
                gap = _steps(image, late, target) - _steps(image, early, target)
                assert gap == (-2 if used[w] == "a" else 2) * UNIT
            # The box's first ")" is already counted.
            below: _Cod = (COMB + 1, lay.col[w][k], "S", 1)
            to = (2, lay.climb[band, role] + 1)
            trip[band, role] = (w, k, 1 + _steps(image, below, to))
    height = max(r for r, _ in lay.cells) + 4 * len(lay.span) + lay.depth
    reads = list(lay.read.values())
    width = max(b - a for a, b in itertools.pairwise(reads))
    wait = height + 2 * width + 4 * len(lay.span) + 4 * UNIT + 40
    begin = 0
    for (band, role), (w, k, t) in trip.items():
        index = band - n - 1
        if w <= n:
            begin = max(begin, comb[w, k] + t - OFFSET[role] - index * wait)
        else:
            gap = index - (w - n - 1)
            wait = max(wait, -(-(comb[w, k] + t - OFFSET[role] + 1) // gap) + 1)
    wait += wait % 2
    read: dict[int, int] = {}
    for band, _, _ in lay.races:
        w, k, t = trip[band, "a"]
        at = begin + (band - n - 1) * wait
        # A cod lands on a cell only on ticks of one parity.
        read[band] = at + (comb[w, k] + t + (read[w] if w > n else 0) - at) % 2
    return {
        (band, role): read[band]
        + OFFSET[role]
        - (read[w] if w > n else 0)
        - comb[w, k]
        - t
        for (band, role), (w, k, t) in trip.items()
    }


def circuit(inputs: Sequence[int], gates: Sequence[Gate]) -> tuple[str, str]:
    """Return a program and its input; the run fails iff the last gate is 1.

    Wires ``0 .. n - 1`` are ``inputs`` and wire ``n + k`` is ``gates[k]``; every
    other run halts.
    """
    lay, extra, period = _timed(len(inputs), tuple(gates))
    plan = {}
    for (band, role), base in extra.items():
        w, _ = next(
            (w, k)
            for w, bs in lay.boxes.items()
            for k, b in enumerate(bs)
            if b == (band, role)
        )
        # An input of 0 comes 2 * UNIT late.
        more = base + (2 * UNIT if w < len(inputs) and not inputs[w] else 0)
        assert more >= 0
        assert more % 2 == 0
        q, rest = divmod(more, 2 * period)
        plan[band, role] = (1 + 2 * q, lay.top - 1 - rest // 2)
    races = len(gates) + 1
    return lay.draw(plan), " ".join(f"{FIRST} {SECOND}" for _ in range(races))
