"""Programs that check a listed run: docs/proofs/cod-emptiness-undecidable.md."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from itertools import product
from typing import NamedTuple

from esolangs.languages.cod.interpreter import _advance, _Cod, _Image, _move, _parse
from esolangs.languages.cod.tests.cod_compiler import Cells, down, draw, right, shuttle
from tests.support.counter_machine import Machine

#: Ticks a unit of a number takes in a comparison, and before the next read.
UNIT, WAIT = 8, 64
#: Depth of the slow shuttle of a delay; the fast one has depth 1.
SLOW = 60
PRIMES = (3, 5)

type Key = tuple[str, int, int]
#: How much an arm adds to its number, and the rounds of its two delays.
type Tuning = dict[Key, tuple[int, int, int]]


class Edge(NamedTuple):
    """From ``x`` at ``source`` to ``y`` at ``target``, where ``above * y = below * x``.

    It applies iff ``x`` is a multiple of ``modulus``, or iff it is not.
    """

    source: int
    target: int
    below: int
    above: int
    modulus: int
    multiple: bool

    def applies(self, x: int) -> bool:
        return (x % self.modulus == 0) == self.multiple

    def residues(self) -> list[int]:
        """Return the odd residues of ``x`` mod ``2 * modulus`` to go on for."""
        return [r for r in range(1, 2 * self.modulus, 2) if self.applies(r)]


class TooSmallError(Exception):
    """The rows kept for offsets and delays do not suffice."""


def graph(machine: Machine, *, endless: bool = False) -> tuple[int, list[Edge]]:
    """Return the sites and edges of a machine without output.

    Sites are added so that no edge is a loop and no two have the same ends, and if
    ``endless`` one before the first state, to which nothing leads.
    """
    sites, edges = len(machine) + 1 + endless, list[Edge]()

    def add(edge: Edge) -> None:
        nonlocal sites
        taken = any(edge[:2] == other[:2] for other in edges)
        if taken or edge.source == edge.target:
            edges.append(edge._replace(target=sites))
            edge = Edge(sites, edge.target, 1, 1, 1, multiple=True)
            sites += 1
        edges.append(edge)

    if endless:
        add(Edge(0, 1, 1, 1, 1, multiple=True))
    for site, (kind, counter, *goes) in enumerate(machine, int(endless)):
        prime = PRIMES[counter]
        to = [target + endless for target in goes]
        if kind == "inc":
            add(Edge(site, to[0], prime, 1, 1, multiple=True))
        else:
            add(Edge(site, to[0], 1, prime, prime, multiple=True))
            add(Edge(site, to[1], 1, 1, prime, multiple=False))
    return sites, edges


def listing(edges: list[Edge], start: int, limit: int) -> list[int]:
    """Return the numbers of the run from ``start``, at most ``limit`` after it."""
    site, numbers = 0, [start]
    for _ in range(limit):
        x = numbers[-1]
        edge = next((e for e in edges if e.source == site and e.applies(x)), None)
        if edge is None:
            break
        numbers.append(x * edge.below // edge.above)
        site = edge.target
    return numbers


def _slots(edges: list[Edge]) -> list[int]:
    """Number the edges so that signals due at one time get different slots."""

    def apart(slots: tuple[int, ...]) -> bool:
        both = list(zip(edges, slots, strict=True))
        for edge, slot in both:
            at = [
                -other
                for e, other in both
                if (e.source, e.below) == (edge.source, edge.below)
            ]
            at += [
                other - slot
                for e, other in both
                if (e.target, e.above) == (edge.target, edge.above)
            ]
            if len(set(at)) < len(at):
                return False
        return True

    top = 1
    while True:
        for slots in product(range(1, top + 1), repeat=len(edges)):
            if apart(slots):
                return list(slots)
        top += 1


class Layout:
    """The program for one tuning, and the cells where its signals are timed."""

    def __init__(
        self,
        sites: int,
        edges: list[Edge],
        tuning: Tuning,
        rows: tuple[int, int],
        *,
        endless: bool,
    ) -> None:
        self.endless = endless
        self.sites, self.edges, self.tuning = sites, edges, tuning
        self.before, self.slow = rows
        self.fast = 75
        self.tags = tags = sites + 2 * len(edges)
        self.cells: Cells = {}
        self.marks: dict[Key, tuple[int, int]] = {}
        self.wire = 73 + self.before + self.slow + self.fast + 3 * SLOW + 10 * tags
        self.col = 4
        start = self._room(self._tag("site", 0))
        down(self.cells, 3, start, ">")
        self._join(start, 4, self._tag("site", 0))
        for site in range(sites):
            self._site(site)
        end = max(self.col + 3, 6 * tags + 8)
        for col in range(2, end + 1):
            self.cells.setdefault((self.wire, col), " ")
        down(self.cells, self.wire, end, "   ")
        down(self.cells, self.wire + 1, 2, "  ")
        # Westward: tags come back raised by ``tags``, and a raised one dies.
        back = ")" * 3 * tags + "<(" * tags + "(" * tags
        right(self.cells, self.wire + 2, 3, back.rjust(end - 3))
        self.cells[0, end + 1] = "~"
        self.lap = 2 * end
        self.text = draw(self.cells)

    def _tag(self, kind: str, index: int) -> int:
        first = {"site": 0, "low": self.sites, "high": self.sites + len(self.edges)}
        return first[kind] + index + 1

    def _room(self, tag: int, extra: int = 0) -> int:
        self.col += max(4 + extra, 2 * tag + 3)
        return self.col

    def _join(self, col: int, top: int, tag: int) -> None:
        """Lead a 0 at ``top`` down to the wire as ``tag``; nothing comes back up."""
        most = 2 * self.tags
        code = (")" * (tag + most)).ljust(self.wire - top - 2 * most)
        down(self.cells, top, col, code + "<(" * most)
        valve = ")" * tag + "<" + "(" * tag + "+"
        right(self.cells, self.wire, col - 2 * tag - 1, valve)

    def _leave(self, col: int, top: int, tag: int, value: int | None = None) -> None:
        """Let only a raised ``tag`` off the wire, up to ``top``, as ``value``."""
        keep = "".join(
            ("<" if k != tag + self.tags else " ") + "("
            for k in range(2 * self.tags, 0, -1)
        )
        if value is not None:
            keep = ")" * (value - tag + self.tags) + keep
        down(self.cells, top, col, keep.rjust(self.wire - top))
        self.cells[self.wire, col] = "+"

    def _site(self, site: int) -> None:
        """Draw a read, and an arm below it for each thing done with the number."""
        self.col += 4
        read = self.col + 1
        self._leave(self.col, 2, self._tag("site", site))
        down(self.cells, 0, read, "...")
        self.marks["read", site, 0] = 2, read
        arms: list[Callable[[], int]] = [self._crash if self.endless else self._pond]
        if self.endless and site == 0:
            arms += [partial(self._crash, step=")", shift=n) for n in range(2)]
        for i, edge in enumerate(self.edges):
            low, high = ("low", i, 0), ("high", i, 0)
            if edge.source == site:
                m, go = edge.modulus, self._tag("site", edge.target)
                arms += [
                    partial(self._send, ("go", i, r), m * WAIT, m, go)
                    for r in edge.residues()
                ]
                rate = WAIT + edge.below * UNIT
                arms.append(partial(self._send, low, rate, 1, self._tag("low", i)))
                # With this no send has to take from a number, which may be small.
                more = self.before if self.endless else 0
                arms.append(partial(self._block, high, rate, more))
            if edge.target == site:
                rate = edge.above * UNIT
                arms.append(partial(self._send, high, rate, 1, self._tag("high", i)))
                arms.append(partial(self._block, low, rate))
        at = read + 1
        for n, arm in enumerate(arms, 1):
            col = arm()
            for between in range(at, col):
                self.cells[2, between] = " "
            self.cells[2, col] = "+" if n < len(arms) else " "
            at = col + 1

    def _pond(self) -> int:
        """Keep an even number forever."""
        col = self.col + 4
        down(self.cells, 3, col, ")")
        shuttle(self.cells, 4, col, "<(", 1)
        right(self.cells, 4, col + 3, "  ")
        down(self.cells, 5, col + 4, ")_ ")
        self.col += 8
        return col

    def _crash(self, step: str = "(", shift: int = 1) -> int:
        """Raise for an even number from 0 up, by two copies that meet.

        If ``step`` adds, raise for a negative one, odd if ``shift`` is 0 and else even,
        and keep a positive one forever.
        """
        col = self.col + 4
        down(self.cells, 3, col, ")" * shift or " ")
        if step == ")":
            self.marks["kept", shift, 0] = 3, col
        shuttle(self.cells, 4, col, "<" + step, 1)
        right(self.cells, 4, col + 3, "   ")
        self.cells[5, col + 5] = " "
        for row, text in enumerate(("   ", " ~ ", "   "), 6):
            right(self.cells, row, col + 4, text)
        self.cells[6, col + 5] = "+"
        self.col += 9
        return col

    def _block(self, key: Key, rate: int, more: int = 0) -> int:
        """Hold an odd number plus ``more`` ``rate`` ticks a unit, in a signal's way."""
        col, top, depth = self.col + 4, 3 + self.before, rate // 2 - 1
        down(self.cells, 3, col, (")" * more).ljust(self.before))
        code = ("<(").ljust(2 * depth) + "<"
        shuttle(self.cells, top, col, code, depth)
        right(self.cells, top, col + 3, "  ")
        self._leave(col + 4, top, self._tag(key[0], key[1]), 1)
        self.marks["in " + key[0], key[1], 0] = top, col + 2
        self.marks["end " + key[0], key[1], 0] = top + 2, col + 2
        self.col += 8
        return col

    def _send(self, key: Key, length: int, step: int, tag: int) -> int:
        """Send ``tag`` after ``length`` ticks for each ``step`` in the number."""
        add, slow, fast = self.tuning.get(key, (0, 1, 1))
        if abs(add) > self.before or slow > self.slow or fast > self.fast:
            raise TooSmallError
        col = self._room(tag, 12) - 12
        self.col = col + 12
        shift = (")" if add > 0 else "(") * abs(add)
        down(self.cells, 3, col, shift.ljust(self.before))
        top = 3 + self.before
        shuttle(self.cells, top, col, "<(" * step, length // 2 - 1)
        for rounds, rows, depth, left in (
            (slow, self.slow, SLOW, col + 4),
            (fast, self.fast, 1, col + 8),
        ):
            right(self.cells, top, left - 1, "  ")
            down(self.cells, top + 1, left, (")" * rounds).ljust(rows))
            top += 1 + rows
            shuttle(self.cells, top, left, "(", depth)
        right(self.cells, top, col + 11, "  ")
        self._join(col + 12, top + 1, tag)
        return col


def _times(layout: Layout, image: _Image, site: int, number: int) -> dict[Key, int]:
    """Follow each descendant of a read alone, and time it at the marked cells."""
    at = {cell: key for key, cell in layout.marks.items()}
    times: dict[Key, int] = {}
    row, col = layout.marks["read", site, 0]
    todo: list[tuple[_Cod, int]] = [((row, col, "E", number), 0)]
    while todo:
        cod, tick = todo.pop()
        r, c, heading = _move(image, cod)
        key = at.get((r, c), ("", 0, 0))
        if key[0] == "read":
            times[key] = tick + 1
            continue
        if key[0] == "kept":
            continue
        after, _ = _advance((cod,), image, ())
        if (key[0][:3] == "in " and heading == "W") or (
            key[0][:4] == "end " and heading == "N" and not after
        ):
            times[key] = tick + 1
        todo += [(child, tick + 1) for child in after]
    return times


def _rounds(ticks: int, rows: tuple[int, int]) -> tuple[int, int] | None:
    """Return odd rounds of the two delays that add ``ticks`` to the least delay."""
    for slow in range(1, rows[0] + 1, 2):
        rest = ticks - (2 * SLOW + 2) * (slow - 1)
        if rest >= 0 and rest % 8 == 0 and 1 + rest // 4 <= rows[1]:
            return slow, 1 + rest // 4
    return None


def _tune(
    sites: int, edges: list[Edge], rows: tuple[int, int], *, endless: bool
) -> Layout:
    """Time a first layout, and return the one whose signals come when they should."""
    draft: Tuning = {
        ("go", i, r): (edge.modulus - r, 1, 1)
        for i, edge in enumerate(edges)
        for r in edge.residues()
    }
    layout = Layout(sites, edges, draft, rows, endless=endless)
    image = _parse(layout.text)
    delays = layout.slow, layout.fast
    # What is left of each time once the number's own part is taken off.
    rest: dict[Key, int] = {}
    for i, edge in enumerate(edges):
        wait, count = WAIT + edge.below * UNIT, edge.above * UNIT
        for r in edge.residues():
            x = r + 2 * edge.modulus
            times = _times(layout, image, edge.source, x)
            rest["go", i, r] = times["read", edge.target, 0] - WAIT * (
                x + edge.modulus - r
            )
            rest["in low", i, 0] = times["in low", i, 0] - wait * x
            rest["end high", i, 0] = times["end high", i, 0] - wait * x
        times = _times(layout, image, edge.target, 15)
        rest["in high", i, 0] = times["in high", i, 0] - count * 15
        rest["end low", i, 0] = times["end low", i, 0] - count * 15

    def solve(
        needs: Sequence[int], have: int, rate: int, adds: Sequence[int]
    ) -> tuple[int, tuple[int, int, int]]:
        for need, add in product(needs, adds):
            rounds = _rounds(need - have - rate * add, delays)
            if rounds:
                return need, (add, *rounds)
        raise TooSmallError

    tuning: Tuning = {}
    lowest = min(
        rest["end high", i, 0] - rest["in high", i, 0] for i in range(len(edges))
    )
    # A signal may come up to 2 * UNIT ticks after its block's end if x and y fit.
    window = range(UNIT - 4, 2 * UNIT - 1)
    for i, (edge, slot) in enumerate(zip(edges, _slots(edges), strict=True)):
        goal = int(lowest - 200 - (slot - 1) * 3.2 * layout.lap)
        goals: Sequence[int] = range(goal, goal + 64)
        m = edge.modulus
        for r in edge.residues():
            adds = range(m - r - 2 * m * ((layout.before - m) // (2 * m)), 1, 2 * m)
            if endless:
                adds = range(m - r, layout.before, 2 * m)
            read, tuning["go", i, r] = solve(goals, rest["go", i, r], WAIT, adds)
            goals = [read]
        _, tuning["high", i, 0] = solve(
            [rest["end high", i, 0] + late - read for late in window],
            rest["in high", i, 0],
            edge.above * UNIT,
            [0],
        )
        _, tuning["low", i, 0] = solve(
            [read + rest["end low", i, 0] + late for late in window],
            rest["in low", i, 0],
            WAIT + edge.below * UNIT,
            range(0, layout.before, 2)
            if endless
            else range(-layout.before + layout.before % 2, 1, 2),
        )
    return Layout(sites, edges, tuning, rows, endless=endless)


def checker(machine: Machine, *, endless: bool = False) -> Layout:
    """Return a program that halts iff its input lists a halting run of ``machine``.

    If ``endless`` it never halts, and runs forever on those inputs alone, which then
    have the first number twice.

    The counters ``a`` and ``b`` are listed as ``c * 3^a * 5^b``, for any one ``c``
    prime to 30 that is large enough.
    """
    sites, edges = graph(machine, endless=endless)
    before = 100
    while True:
        try:
            return _tune(sites, edges, (before, before - 39), endless=endless)
        except TooSmallError:
            before += 40
