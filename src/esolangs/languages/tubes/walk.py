"""Walk a state machine over the inputs, one loop and three rows a state.

The function pointer's lane is the state and the memory pointer is the count.
A lane runs west, steps the memory pointer one cell west and tests that cell::

    ▷◆┬═───    a 1 marks the end: print it, or by ``╤`` the 0 beside it
      └◇┬──    a fresh 0 reads the input there, and a 0 goes on east
        └──    a 1 goes on east

The marker stands ``n + 1`` cells west of where row 0 leaves the memory pointer.
Each of a state's two edges runs east to the column of the state it goes to,
then down or up it to that state's lane.

Wires cross on ``┼``, which passes 0 and 3 east, 1 down or west, and 2 up, and
turns 1 down and 2 up from the west: ``◉`` sets the cell in the blank columns
left for it.  A lane whose edges come from both sides holds 1 or 2, so it may
cross no column; one whose edges all come from below adds 3 first.

Two numbers' bits come in step from cells filled first (:func:`paired_walk`): the
marker, then a bit of each in turn, two more than it, and the walk goes west
from the last.  A lane then reads nothing, and its cell sends it three ways::

      ┌───    a 0 is a 2 and goes up, then east
    ▷◆┼═──    the marker is a 1: print it, or by ``╪`` the 0 beside it
      └───    a 1 is a 3, which three arms take for a 0, and goes down
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator

from esolangs.generation.grid import grid_rank
from esolangs.generation.machine import Machine, machine, numberings
from esolangs.generation.projection import named_orders, read_at

#: Read a bit, two more than it, and go a cell east past the other number's.
_KEEP = "◇◉◉══"


def walk(found: Machine, n: int) -> str | None:
    """Return the smallest grid of ``found`` over the state orders tried."""
    grids = (_Wires(drawn, order).draw(n) for drawn, order in _orders(found))
    return min(filter(None, grids), key=grid_rank, default=None)


def paired_walk(table: str, n: int) -> str | None:
    """Return the smallest grid that takes ``n`` inputs' halves in step, if any.

    ``n`` is even and at least 4.
    """
    *_, back = named_orders(range(n))
    if (found := machine(read_at(table, back, n))) is None:
        return None
    grids = (_Wires(drawn, order, held=True).draw(n) for drawn, order in _orders(found))
    return min(filter(None, grids), key=grid_rank, default=None)


def _orders(found: Machine) -> Iterator[tuple[Machine, list[int]]]:
    """Yield the states from the top: by age, by use, chained, and as numbered.

    A chain goes on to the oldest left that the last one moves to, or of all.
    """
    uses = Counter(to for half in found.moves for to in half)
    ages = [*range(len(found.answers))]
    left = [state for state in ages if state != found.start]
    chain = [found.start]
    while left:
        ahead = {half[chain[-1]] for half in found.moves}
        chain.append(next((state for state in left if state in ahead), left[0]))
        left.remove(chain[-1])
    for order in (ages, sorted(ages, key=lambda state: uses[state]), chain):
        yield found, order
        yield found, order[::-1]
    for drawn in numberings(found):
        yield drawn, ages
        yield drawn, ages[::-1]


class _Wires:
    """The lanes, the edges to them, and the columns the edges take."""

    def __init__(self, found: Machine, order: list[int], *, held: bool = False) -> None:
        self.found = found
        self.held = held
        #: The first column east of the states' own drawing.
        self.east = 4 if held else 5
        self.lane = {state: 1 + held + 3 * at for at, state in enumerate(order)}
        #: Each edge's state by its row; row 0 is the way in.
        self.edges = {0: found.start}
        for state, row in self.lane.items():
            zero, one = (half[state] for half in found.moves)
            # A move that no row makes goes where the other one does.
            for down, to in (
                (1 - 2 * held, one if zero is None else zero),
                (2 - held, one),
            ):
                if (to := zero if to is None else to) is not None:
                    self.edges[row + down] = to
        self.rows: dict[int, list[int]] = {}
        for row, to in self.edges.items():
            self.rows.setdefault(to, []).append(row)
        self.span = {
            to: (min(*rows, self.lane[to]), max(*rows, self.lane[to]))
            for to, rows in self.rows.items()
        }
        self.columns: list[list[int]] = []
        self.where: dict[int, int] = {}
        #: The cells that hold ``◉``, and each column's place.
        self.adds: set[tuple[int, int]] = set()
        self.places: list[int] = []
        self.entry = 0

    def draw(self, n: int) -> str | None:
        """Return the grid for ``n`` inputs, or None if a lane cannot cross."""
        if not self._assign():
            return None
        width = self._space()
        canvas = self._states()
        self._wire(canvas)
        self._enter(canvas, n, width)
        top = min(y for _, y in canvas)
        rows = [""] * (max(y for _, y in canvas) + 1 - top)
        for x, y in sorted(canvas):
            rows[y - top] = rows[y - top].ljust(x) + canvas[x, y]
        return "\n".join(rows)

    def _assign(self) -> bool:
        """Give each lane's edges a column, the shortest first; False if stuck.

        Two may share one where their rows do not meet.
        """
        left = sorted(
            self.span,
            key=lambda to: (self.span[to][1] - self.span[to][0], self.lane[to]),
        )
        both = {to for to in left if self._sides(to) == {False, True}}
        while left:
            column: list[int] = []
            for to in left:
                low, high = self.span[to]
                if any(
                    low <= self.span[other][1] and self.span[other][0] <= high
                    for other in column
                ) or any(
                    other in both and other != to and low <= self.lane[other] <= high
                    for other in left
                    if other not in column
                ):
                    continue
                column.append(to)
            if not column:
                return False
            self.where |= dict.fromkeys(column, len(self.columns))
            self.columns.append(column)
            left = [to for to in left if to not in column]
        return True

    def _sides(self, to: int) -> set[bool]:
        """Return whether the edges to ``to`` come from below."""
        return {row > self.lane[to] for row in self.rows[to]}

    def _busy(self, column: int, row: int) -> bool:
        """Return whether a wire in ``column`` meets ``row``."""
        return any(
            self.span[to][0] <= row <= self.span[to][1] for to in self.columns[column]
        )

    def _crosses(self, to: int) -> bool:
        """Return whether ``to``'s lane crosses a column on its way west."""
        return any(self._busy(at, self.lane[to]) for at in range(self.where[to]))

    def _turns(self, row: int) -> bool:
        """Return whether ``row``'s edge meets a ``┼`` or ``┤`` from its column on."""
        to = self.edges[row]
        lane, (low, high) = self.lane[to], self.span[to]
        first, last = min(row, lane), max(row, lane)
        return (
            low < row < high
            or low < lane < high
            or self._crosses(to)
            or any(
                first <= other <= last and self.where[at] >= self.where[to]
                for other, at in self.edges.items()
                if other != row
            )
            or any(
                first < self.lane[at] < last and where > self.where[to]
                for at, where in self.where.items()
            )
        )

    def _space(self) -> int:
        """Place the columns, blank ones between for ``◉``; return the width."""
        x = self.east
        # A 1's edge starts on the 1 it read, the others on a 0.
        held = {
            row: int(row % 3 == 0) + 2 * self.held if row else 0 for row in self.edges
        }
        blank: dict[int, list[int]] = {
            row: [] for row in (*self.edges, *self.lane.values())
        }
        for at, column in enumerate(self.columns):
            adds: dict[int, int] = {}
            for row, to in self.edges.items():
                if self.where[to] == at and self._turns(row):
                    goal = 1 if row < self.lane[to] else 2
                elif self.where[to] > at and self._busy(at, row):
                    goal = 3 * (held[row] > 0)
                else:
                    continue
                adds[row] = (goal - held[row]) % 4
                held[row] = goal
            for to in column:
                if self._sides(to) == {True} and self._crosses(to):
                    adds[self.lane[to]] = 3
            # Row 0 has its own room.
            room = [count - len(blank[row]) for row, count in adds.items() if row]
            for _ in range(max(0, 0, *room)):
                for free in blank.values():
                    free.append(x)
                x += 1
            for row, count in adds.items():
                if row:
                    spots = blank[row][len(blank[row]) - count :]
                    self.adds |= {(spot, row) for spot in spots}
                else:
                    self.entry = count
            for row, free in blank.items():
                if row in adds or self._busy(at, row):
                    free.clear()
                else:
                    free.append(x)
            self.places.append(x)
            x += 1
        return x

    def _states(self) -> dict[tuple[int, int], str]:
        """Return the canvas with each state's lane, test, print and read."""
        canvas: dict[tuple[int, int], str] = {}
        for state, row in self.lane.items():
            if self.held:
                _put(canvas, 0, row, f"▷◆{'┼' if self.found.answers[state] else '╪'}═")
                if row + 1 in self.edges:
                    _put(canvas, 2, row - 1, "┌─")
                    _put(canvas, 2, row + 1, "└─")
                continue
            answer = "┬" if self.found.answers[state] else "╤"
            _put(canvas, 0, row, f"▷◆{answer}═─")
            if row + 1 in self.edges:
                _put(canvas, 2, row + 1, "└◇┬")
                canvas[4, row + 2] = "└"
        return canvas

    def _wire(self, canvas: dict[tuple[int, int], str]) -> None:
        """Draw the lanes and edges east of the states, then the columns."""
        ends = {row: to for to, row in self.lane.items() if to in self.where}
        ends |= {row: to for row, to in self.edges.items() if row}
        for row, to in ends.items():
            for x in range(self.east, self.places[self.where[to]]):
                canvas[x, row] = "◉" if (x, row) in self.adds else "─"
        for to, (low, high) in self.span.items():
            x = self.places[self.where[to]]
            for row in range(low, high + 1):
                if (x, row) in canvas:
                    glyph = "┼"
                elif row != self.lane[to] and row not in self.rows[to]:
                    glyph = "│"
                elif row in (low, high):
                    glyph = "┐" if row == low else "┘"
                else:
                    glyph = "┤" if row == self.lane[to] else "┼"
                canvas[x, row] = glyph

    def _enter(self, canvas: dict[tuple[int, int], str], n: int, width: int) -> None:
        """Draw the marker, any reads ahead and the way to the first lane.

        The way winds east and west above the states, no wider than they are.
        """
        x = self.places[self.where[self.found.start]]
        ways, adds = ["◉" + "═" * (n + 1)], "◉" * self.entry
        if self.held:
            reads = _KEEP * (n // 2)
            ways = ["◉═" + reads[:-2], "═" * (n - 3), reads[:-1]]
        room = max(width, x + len(adds) + 2) - 2
        rows: list[str] = []
        for way in ways:
            for at in range(0, len(way), room):
                # Only a turn stands between two rows of one way.
                rows += [""] * (at > 0) + [way[at : at + room]]
        if 1 + len(rows[-1]) + len(adds) <= x:
            head = "▶└"[len(rows) > 1]
            _put(canvas, 0, 0, (head + rows.pop()).ljust(x - len(adds), "─") + adds)
        else:
            for at in range(x):
                canvas.pop((at, 0), None)
            _put(canvas, x, 0, "┌" + adds.rjust(room - x, "─") + "┘")
        for at, row in enumerate(rows):
            ends = "┌┘" if at % 2 else ("└┐" if at else "▶┐")
            line = row.rjust(room, "─") if at % 2 else row.ljust(room, "─")
            _put(canvas, 0, at - len(rows), ends[0] + line + ends[1])


def _put(canvas: dict[tuple[int, int], str], x: int, y: int, text: str) -> None:
    for at, glyph in enumerate(text, x):
        if glyph != " ":
            canvas[at, y] = glyph
