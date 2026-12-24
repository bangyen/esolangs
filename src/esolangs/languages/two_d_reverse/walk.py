r"""2D-Reverse programs that walk the inputs with one test a state.

The input row lays the inputs out east of memory pointer 1 and ends them with
(0, -1), which ``x`` reads as 0 and ``X`` as nonzero; the pointer rewinds, and
each state's test steps it east, ``x`` sending a 1 north and ``X`` then a 0
north and the end south.  A state's arrivals are joined on ``x`` and run off
the east edge, wrapping back to the test.  A move into a state whose answer is
settled halts where it stands.

Two numbers walk in step where the pointer's way back places the second's bits
between the first's.  Placed heading west, a 1 is -1: as nonzero as 1, but no
answer.
"""

from collections.abc import Iterator

from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import essential_inputs, read_at

#: The most states tried: area grows with their square, and at n=12 the walks
#: of longest-run parity (20) and a 3-select mux (17) lose, 6,071 to 5,995
#: and 15,241 to 1,217 characters.
_STATES = 12
#: The first column past every test and halt.
_EAST = 6

type _Cells = dict[tuple[int, int], str]
#: A move between two states: the source (None: the start), the bit, the target.
type _Edge = tuple[int | None, int, int]
#: A memory cell's (horizontal, vertical).
type _Value = tuple[int, int]


def _settled(found: Machine) -> dict[int, bool]:
    """Return the states whose answer no later input can change."""
    settled: dict[int, bool] = {}
    for answer in (False, True):
        kept = {s for s, own in enumerate(found.answers) if own in (None, answer)}
        # Drop the states with a move out until none has one.
        while out := {
            s for s in kept for half in found.moves if half[s] not in {None, *kept}
        }:
            kept -= out
        settled |= dict.fromkeys(kept, answer)
    return settled


def _orders(edges: list[_Edge]) -> Iterator[list[_Edge]]:
    """Yield column orders: as found, by target either way, by source backwards."""
    yield edges
    yield sorted(edges, key=lambda edge: edge[2])
    yield sorted(edges, key=lambda edge: -edge[2])
    yield sorted(edges, key=lambda edge: -1 if edge[0] is None else -edge[0])


class _Drawing:
    """One column order: test rows on top, then a band for each state left.

    A state whose arrivals' columns are all east of its departures joins them
    on its own three rows; the others join below and climb back.
    """

    def __init__(self, live: list[int], edges: list[_Edge], *, inline: bool) -> None:
        self.cells: _Cells = {}
        self.row = {state: 3 + 4 * at for at, state in enumerate(live)}
        out = {
            state: [
                at
                for at, (source, bit, target) in enumerate(edges)
                if source == state and not (target == state and bit == 0)
            ]
            for state in live
        }
        self.own = set()
        below = 2 + 4 * len(live)
        self.join = {}
        for state in live:
            into = [
                at
                for at, (source, bit, target) in enumerate(edges)
                if target == state and not (source == state and bit == 0)
            ]
            if inline and all(a > d for a in into for d in out[state]):
                self.own.add(state)
                self.join[state] = self.row[state]
            else:
                self.join[state] = below + 1
                below += 3

    def put(self, x: int, y: int, text: str) -> None:
        for k, char in enumerate(text):
            if self.cells.setdefault((x + k, y), char) != char:
                raise AssertionError(f"two cells at {(x + k, y)}")


def _merge(
    drawing: _Drawing,
    x: int,
    q: int,
    leave: int,
    value: _Value,
    held: set[_Value],
) -> tuple[int, set[_Value]]:
    """Join the arrival from row ``leave``, turning at column ``x``, onto row ``q``.

    ``held`` are the values the joined path may carry, all horizontally zero or
    all not.  ``x`` takes a zero cell from above and a nonzero one from below,
    so one side is retagged when both agree: ``+`` or ``C``.
    """
    nonzero = next(iter(held))[0] != 0
    tag = ""
    if nonzero == (value[0] != 0):
        tag = "C" if value[0] else "+"
        value = (value[1], -value[0]) if value[0] else (1, value[1])
    # The newcomer's side of the joined row: below if it is the nonzero one.
    side = 1 if value[0] else -1
    turn = x + 3
    # Already on that row, it runs straight in.
    if leave != q + side:
        _turn(drawing, x, leave, q + side)
    if tag:
        drawing.put(x + 2, q + side, tag)
    drawing.put(turn, q + side, "/" if side > 0 else "\\")
    up, down = ("/", "/") if side > 0 else ("\\", "\\")
    drawing.put(x + 1, q, up)
    drawing.put(x + 1, q - side, down)
    drawing.put(turn, q - side, "\\" if side > 0 else "/")
    drawing.put(turn, q, "x")
    return turn + 1, held | {value}


def _turn(drawing: _Drawing, x: int, leave: int, to: int) -> None:
    """Move an eastbound path in column ``x`` from row ``leave`` to row ``to``.

    The start comes west along row 1, where ``/`` turns it down.
    """
    mirror = "\\" if leave < to else "/"
    drawing.put(x, leave, "/" if leave == 1 else mirror)
    drawing.put(x, to, mirror)


def _draw(
    found: Machine,
    live: list[int],
    settled: dict[int, bool],
    edges: list[_Edge],
    head: str,
    back: str,
    *,
    inline: bool,
) -> _Cells:
    """Draw one column order, the pointer rewinding over ``back``."""
    drawing = _Drawing(live, edges, inline=inline)
    put = drawing.put
    for state in live:
        r = drawing.row[state]
        put(0, r, "1x")
        put(1, r - 1, "/")
        put(1, r + 1, "\\X")
        put(2, r, "/")
        if (answer := found.answers[state]) is not None:
            put(2, r + 2, "\\1+@" if answer else "\\1@")
        for bit, (x, y) in enumerate(((3, r), (2, r - 1))):
            to = found.moves[bit][state]
            if to is not None and to in settled:
                # The cell under pointer 1 still holds the bit just read.
                halt = "@" if bit == settled[to] else "2s@" if bit else "+@"
                if halt == "@" and bit and "?" in back:
                    halt = "2s+@"
                put(x, y, halt)

    # The values a state's joined path may hold, and the column it has reached.
    held: dict[int, set[_Value]] = {}
    x = _EAST
    start_column = None
    for source, bit, target in edges:
        q = drawing.join[target]
        value = (bit, 0)
        # The 0 path already runs along its own row.
        if source == target and bit == 0 and target in drawing.own:
            if target in held:
                raise AssertionError("the row's own path joins first")
            held[target] = {value}
            continue
        leave = 1 if source is None else drawing.row[source] - bit
        if target not in held:
            _turn(drawing, x, leave, q)
            start_column = x if source is None else start_column
            held[target] = {value}
            x += 1
            continue
        mixed = {cell[0] != 0 for cell in held[target]}
        if len(mixed) > 1:
            # Zero the joined path: C where no vertical value can turn up,
            # else swap in a fresh cell of memory 2.
            if all(cell[1] == 0 for cell in held[target]):
                put(x, q, "C")
                held[target] = {(0, -cell[0]) for cell in held[target]}
                x += 1
            else:
                put(x, q, "2s")
                held[target] = {(0, 0)}
                x += 2
        start_column = x if source is None else start_column
        x, held[target] = _merge(drawing, x, q, leave, value, held[target])

    for state in live:
        if state not in drawing.own:
            q, r = drawing.join[state], drawing.row[state]
            put(x, q, "/")
            put(x, r, "/")
            x += 1

    # The input row, then pointer 1 back to the cell west of the first input.
    assert start_column is not None
    end = max(len(head), start_column + len(back) + 1)
    put(0, 0, head)
    put(end, 0, "\\")
    put(end - len(back), 1, back + "/")
    return drawing.cells


def _chars(cells: _Cells) -> int:
    """Rendered length: each row to its last cell, newlines between."""
    ends: dict[int, int] = {}
    for x, y in cells:
        ends[y] = max(ends.get(y, -1), x)
    height = max(ends) + 1
    return sum(ends.get(y, -1) + 1 for y in range(height)) + height - 1


def _live(found: Machine, settled: dict[int, bool]) -> tuple[list[int], list[_Edge]]:
    """Return the states left to draw and the moves into them, the start first."""
    live = [state for state in range(len(found.answers)) if state not in settled]
    edges: list[_Edge] = [(None, 0, found.start)]
    edges += [
        (state, bit, to)
        for state in live
        for bit in (0, 1)
        if (to := found.moves[bit][state]) is not None and to not in settled
    ]
    return live, edges


def walk(table: str, limit: int) -> _Cells | None:
    """Return the smallest walk of ``table`` under ``limit`` characters, or None."""
    n = len(table).bit_length() - 1
    used = essential_inputs(table, n)
    if len(used) < 2:
        return None
    # An ignored input is swapped out of its cell, which the next one reuses.
    inputs = ["?1" if i in used else "?2s" for i in range(n)]
    head = "$1" + "".join(inputs) + "+C"
    rows = [(machine(read_at(table, used, n), _STATES), head, "1" * (len(used) + 1))]
    if n % 2 == 0:
        half = n // 2
        step = [i for pair in range(half) for i in (pair, half + pair)]
        found = machine(read_at(table, step, n), _STATES)
        rows.append((found, "$1" + "?11" * half + "+C", "1" + "1?1" * half))
    best = None
    size = limit
    for found, head, back in rows:
        if found is None or found.start in (settled := _settled(found)):
            continue
        live, edges = _live(found, settled)
        # A test takes four rows and some ten characters.
        if 16 * len(live) >= size:
            continue
        for columns in _orders(edges):
            # A row's own 0 loop must be the first arrival it joins.
            first = sorted(columns, key=lambda e: not (e[0] == e[2] and e[1] == 0))
            for inline in (True, False):
                cells = _draw(found, live, settled, first, head, back, inline=inline)
                if (chars := _chars(cells)) < size:
                    best, size = cells, chars
    return best
