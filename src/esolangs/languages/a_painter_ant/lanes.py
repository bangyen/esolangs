"""A Painter Ant state-machine walk: the ant's row is the state.

A state (:mod:`esolangs.generation.machine`) is a lane, two rows apart, and
every input is one stage, ``4S`` columns right and ``4S + 1`` rows down for
``S`` states.  The setter is the stage's first letter: under a black cell
``n`` climbs a row and ``N`` stays, so state ``s`` and bit ``b`` have row
``2s + b`` to themselves.  Runs of ``e``, ``s`` and ``e`` then move every ant
to a white cell's near side: east to a column of its own, south to its next
lane, east to the shared column.  One stop per move and per state, so any
move table is wired without a crossing, and a run of ``s`` takes the ant
below the stops before the next stage.

A pass opens with ``eee``, ``n`` and ``w`` runs, which on the first pass's
black grid only carry the ant to the drawing's corner, and later bring it
back there from either answer.  The stops are painted from that corner:
``eE`` steps once unless the cell ahead is black and the one past it white,
``Ee`` unless the reverse.  Cells white on the first pass stay white, so one
of the pairs steps once on the first pass and on every later one.
"""

from __future__ import annotations

from collections.abc import Iterable

from esolangs.generation.machine import Machine
from esolangs.generation.template import InputSlot, TemplateToken

Cell = tuple[int, int]


class Brush:
    """Paint cells, stepping the same way on the first pass and later ones."""

    def __init__(self, final: set[Cell]) -> None:
        """``final`` is every cell that ends white."""
        self.final = final
        self.painted: set[Cell] = set()
        self.x = self.y = 0
        self.text: list[str] = []

    def go(self, x: int, y: int) -> None:
        """Walk to ``(x, y)``, the columns first."""
        while (self.x, self.y) != (x, y):
            dx = (x > self.x) - (x < self.x)
            dy = 0 if dx else (y > self.y) - (y < self.y)
            letter = "we"[dx > 0] if dx else "ns"[dy > 0]
            ahead = (self.x + dx, self.y + dy)
            beyond = (ahead[0] + dx, ahead[1] + dy)
            # ``eE`` overshoots from a black cell onto a white one past it.
            grids = (self.painted, self.final)
            if any(ahead not in grid and beyond in grid for grid in grids):
                self.text.append(letter.upper() + letter)
            else:
                self.text.append(letter + letter.upper())
            self.x, self.y = ahead

    def paint(self, x: int, y: int) -> None:
        """Make ``(x, y)`` white."""
        self.go(x, y)
        self.text.append("P")
        self.painted.add((x, y))

    def fill(self, cells: Iterable[Cell]) -> None:
        """Paint ``cells``, always the nearest next, the earliest of a tie."""
        left = list(cells)
        while left:
            near = min(left, key=lambda c: abs(c[0] - self.x) + abs(c[1] - self.y))
            left.remove(near)
            self.paint(*near)


def lanes(found: Machine, inputs: int, slot: InputSlot) -> list[TemplateToken]:
    """Return the program walking ``found`` over ``inputs`` inputs."""
    states = len(found.answers)
    width, drop = 4 * states, 4 * states + 1
    stops: list[Cell] = []
    for stage in range(inputs):
        x, y = width * stage, 2 + drop * stage
        lane = y + 2 * states  # the next lanes, before the run below the stops
        targets: set[int] = set()
        for state in range(states):
            for bit in (0, 1):
                after = found.moves[bit][state]
                if after is None:
                    continue
                key = 2 * state + bit
                column = x + 1 + 2 * key
                stops.append((column + 1, y - 1 + key))
                stops.append((column, lane + 2 * after + 1))
                targets.add(after)
        stops += [(x + width + 1, lane + 2 * after) for after in sorted(targets)]
    end, lane = width * inputs, 2 + drop * (inputs - 1) + 2 * states
    answers = [
        (state, one) for state, one in enumerate(found.answers) if one is not None
    ]
    # ``E`` moves onto a white cell only; the wall past it stops ``eee``.
    stops += [(end + 1, lane + 2 * state + 1) for state, one in answers if one]
    stops += [(end + 3, lane + 2 * state + 1) for state, _ in answers]
    stops += [(end + 2, -1), (-1, 0)]
    brush = Brush(set(stops))
    # Nearest next: stage by stage as listed was 73% longer on three states.
    brush.fill(stops)
    brush.go(0, 2 + 2 * found.start)
    home = "eee" + "n" * (lane + 2 * states) + "w" * (end + 2)
    out: list[TemplateToken] = [home + "".join(brush.text)]
    reach = "e" * (width - 1)
    for stage in range(inputs):
        below = "s" * (2 * states + 1) if stage < inputs - 1 else "sE"
        out += [slot, reach + "s" * (width - 1) + reach + below]
    return out
