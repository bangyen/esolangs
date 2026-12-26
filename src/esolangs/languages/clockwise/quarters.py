"""Clockwise's four-quarter lookup: two countdowns each side of one lane band.

Rows: A on 0 and 1 (add, count), A' on 2 and 3, lanes on 4 to 7, B on 8 and 9
and B' on 10 and 11 (both turned half a turn), the way home on 12.  Input 0
picks the side, input 1 the quarter.  A's last round comes down through A'
where A' has a ``+`` over a ``-``, so it reaches the lanes at 0; B' climbs
through B alike.  Lane rows alternate ``+`` and ``-`` between their ``!``, so
a pointer that crosses one of each on its way to its lane passes at 0 and
both still part their rows.
"""

from collections.abc import Iterator, Sequence
from itertools import combinations, permutations
from typing import NamedTuple

_LANES = 4
# Lane rows from the top: x, constant, not x, constant for the upper half;
# constant, not x, x, constant for the lower, its bottom row tried first.
_UPPER = {"X": (0,), "C": (1, 3), "N": (2,)}
_LOWER = {"C": (3, 0), "N": (1,), "X": (2,)}
_KIND = {"00": "C", "11": "C", "01": "X", "10": "N"}
# Lane rows' tails west to east: the upper's run west, the lower's east.
_UPPER_TAIL = {"X": "S;" + "." * 7, "N": "S;+" + "." * 7, "C": "S;"}
_LOWER_TAIL = {"X": "." * 7 + ";S", "N": "." * 7 + "+;S", "C": ";S"}
_DIGIT = "S;+;;+;;;S"
# A second entry waits at most two columns, so a move is taken only if three
# more can follow it; the most entries in two more columns picks among those.
_LOOK = 3
_GAIN = 2

type _Separators = tuple[tuple[int, tuple[int, ...]], ...]


class _Row(NamedTuple):
    """A lane row's last entry, separator parity, owed separator, free cells."""

    last: str | None
    parity: int
    forced: int
    free: tuple[int, ...]


class _Side(NamedTuple):
    """A half's next pair, wait for its second entry, columns since each's last."""

    pair: int
    due: int
    first: int
    second: int


class _State(NamedTuple):
    upper: _Side
    lower: _Side
    rows: tuple[_Row, ...]


class _Move(NamedTuple):
    state: _State
    column: int
    entries: tuple[tuple[str, int], ...]
    separators: _Separators


def _pairings(rows: tuple[int, ...]) -> list[tuple[int, ...]]:
    """The sets of ``+`` and ``-`` rows, one of each a pair, a pointer can cross."""
    plus = [r for r in rows if r % 2 == 0]
    minus = [r for r in rows if r % 2]
    found: list[tuple[int, ...]] = [()]
    for m in range(1, min(len(plus), len(minus)) + 1):
        for ps in combinations(plus, m):
            found += [ps + ms for ms in permutations(minus, m)]
    return found


_CROSSINGS = {
    rows: _pairings(rows)
    for rows in {tuple(range(a)) for a in range(_LANES + 1)}
    | {tuple(range(b + 1, _LANES)) for b in range(_LANES)}
}


class _Placer:
    """Place the four countdowns' entries west to east by a fixed rule."""

    def __init__(self, quarters: Sequence[Sequence[str]]) -> None:
        self.upper = quarters[0], quarters[1]
        self.lower = quarters[2], quarters[3]
        self.pairs = len(quarters[0])

    def _side(
        self, seqs: tuple[Sequence[str], Sequence[str]], side: _Side
    ) -> list[tuple[str | None, str, _Side]]:
        """A half's options: its second entry when due, else a first or none."""
        first, second = min(side.first + 1, 3), min(side.second + 1, 3)
        if side.due == 1:
            return [(seqs[1][side.pair], "2", _Side(side.pair + 1, 0, first, 1))]
        idle = side._replace(due=max(side.due - 1, 0), first=first, second=second)
        if side.due:
            return [(None, "", idle)]
        found: list[tuple[str | None, str, _Side]] = []
        if side.pair < self.pairs and side.first >= 3:
            found += [
                (seqs[0][side.pair], "1", _Side(side.pair, d, 1, second))
                for d in (1, 2)
                if side.second + d >= 3
            ]
        return [*found, (None, "", idle)]

    def moves(self, state: _State, x: int) -> list[_Move]:
        """Every move at column ``x``, best first.

        Most entries, then the half behind, the most free cells left and
        crossings that give a row its separator.
        """
        found = []
        behind = state.upper.pair <= state.lower.pair
        for up, ustream, upper in self._side(self.upper, state.upper):
            for low, lstream, lower in self._side(self.lower, state.lower):
                for a in _UPPER[_KIND[up]] if up else (None,):
                    for b in _LOWER[_KIND[low]] if low else (None,):
                        if a is not None and b is not None and a > b:
                            continue
                        entries: tuple[tuple[str, int], ...] = ()
                        if a is not None:
                            entries += (("U" + ustream, a),)
                        if b is not None:
                            entries += (("L" + lstream, b),)
                        ahead = (a is not None) if behind else (b is not None)
                        for rows, seps, useful, slack in self._lanes(
                            state.rows, x, (up, a), (low, b)
                        ):
                            key = (-len(entries), -ahead, -slack, -useful)
                            move = _Move(_State(upper, lower, rows), x, entries, seps)
                            found.append((key, move))
        found.sort(key=lambda item: item[0])
        return [move for _, move in found]

    def _lanes(
        self,
        rows: tuple[_Row, ...],
        x: int,
        upper: tuple[str | None, int | None],
        lower: tuple[str | None, int | None],
    ) -> Iterator[tuple[tuple[_Row, ...], _Separators, int, int]]:
        """The band after this column's entries, for each pair of crossings."""
        (up, a), (low, b) = upper, lower
        above = tuple(range(a if a is not None else 0))
        below = tuple(range(b + 1, _LANES)) if b is not None else ()
        for cross_up in _CROSSINGS[above]:
            for cross_low in _CROSSINGS[below]:
                forced = set(cross_up) | set(cross_low)
                new: list[_Row] = []
                seps: list[tuple[int, tuple[int, ...]]] = []
                useful = 0
                for r, row in enumerate(rows):
                    kind = (
                        "S" if r == a == b else "U" if r == a else "L" if r == b else ""
                    )
                    if not kind:
                        if r in forced:
                            useful += (
                                row.last is not None and not row.forced and not row.free
                            )
                            new.append(row._replace(parity=row.parity ^ 1, forced=1))
                            seps.append((r, (x,)))
                        elif r in above or r in below:
                            new.append(row)
                        else:
                            new.append(row._replace(free=(*row.free, x)[-3:]))
                        continue
                    if (
                        k := _separators(
                            row, kind, up if r == a else None, low if r == b else None
                        )
                    ) is None:
                        break
                    seps.append((r, row.free[len(row.free) - k :] if k else ()))
                    new.append(_Row(kind, (row.parity + k) % 2, 0, ()))
                else:
                    # A crossing is drawn only to give a row its separator.
                    if not forced or useful:
                        slack = sum(len(row.free) + 2 * row.forced for row in new)
                        yield tuple(new), tuple(seps), useful, slack

    def done(self, state: _State) -> bool:
        """Whether every pair of both halves has both entries."""
        return (
            state.upper.pair == state.lower.pair == self.pairs
            and not state.upper.due
            and not state.lower.due
        )

    def place(self) -> list[_Move]:
        """Each column takes the move that can go on and places most soon."""
        state = _State(
            _Side(0, 0, 3, 3), _Side(0, 0, 3, 3), (_Row(None, 0, 0, ()),) * _LANES
        )
        alive: dict[tuple[_State, int], bool] = {}
        gain: dict[tuple[_State, int], int] = {}

        def lives(s: _State, x: int, depth: int) -> bool:
            if depth == 0 or self.done(s):
                return True
            if (s, depth) not in alive:
                alive[s, depth] = any(
                    lives(m.state, x + 1, depth - 1) for m in self.moves(s, x)
                )
            return alive[s, depth]

        def best(s: _State, x: int, depth: int) -> int:
            if depth == 0 or self.done(s):
                return 0
            if (s, depth) not in gain:
                gain[s, depth] = max(
                    (
                        len(m.entries) + best(m.state, x + 1, depth - 1)
                        for m in self.moves(s, x)
                    ),
                    default=-1,
                )
            return gain[s, depth]

        chosen: list[_Move] = []
        while not self.done(state):
            x = len(chosen)
            alive.clear()
            gain.clear()
            options = [m for m in self.moves(state, x) if lives(m.state, x + 1, _LOOK)]
            if not options:
                raise AssertionError(f"no lane move at column {x}")
            move = max(
                options, key=lambda m: len(m.entries) + best(m.state, x + 1, _GAIN)
            )
            chosen.append(move)
            state = move.state
        return chosen


def _separators(row: _Row, kind: str, up: str | None, low: str | None) -> int | None:
    """How many free cells an entry takes as separators, or None if it cannot.

    A ``+`` parts two ``!`` unless the west is the upper's and the east the
    lower's; a constant takes the parity of the separators west of it, and the
    lower's, east of it, the same once the row's count is made even.
    """
    want = None
    for pair in (up, low):
        if pair in ("00", "11"):
            if want is not None and want != int(pair[0]):
                return None
            want = int(pair[0])
    least = int(row.last is not None and (row.last, kind) != ("U", "L"))
    for k in range(max(0, least - row.forced), len(row.free) + 1):
        if want is None or (row.parity + k) % 2 == want:
            return k
    return None


def _quarters(table: str) -> list[list[str]]:
    """A', A, B' and B's pairs west to east; the lower turned, so reversed."""
    q = len(table) // 4
    parts = [
        [table[at : at + 2] for at in range(k * q, (k + 1) * q, 2)] for k in range(4)
    ]
    return [parts[2], parts[3], parts[1][::-1], parts[0][::-1]]


class _Cells:
    """Sparse grid that refuses two characters in one cell."""

    def __init__(self) -> None:
        self.cells: dict[tuple[int, int], str] = {}

    def lay(self, y: int, x: int, line: str) -> None:
        """Write ``line`` east from ``(y, x)``, all but its blanks."""
        for at, char in enumerate(line, x):
            if char != " " and self.cells.setdefault((y, at), char) != char:
                raise AssertionError(f"two cells at {(y, at)}")

    def render(self) -> str:
        width = max(x for _, x in self.cells) + 1
        grid = [[" "] * width for _ in range(13)]
        for (y, x), char in self.cells.items():
            grid[y][x] = char
        return "\n".join("".join(row).rstrip() for row in grid)


def _west(grid: _Cells) -> int:
    """Lay the start, lower corners, upper turn-abouts and tails; return x0."""
    # Input 0 then 1 on row 0; a 0 turns down column 17 and reads 1 there.
    grid.lay(0, 0, _DIGIT + "." * 7 + "!" + "." * 7 + "!S")
    for y in range(1, 8):
        grid.lay(y, 17, ".")
    # B joins at (9,17); B' at (11,17), the - between taking 1 to 0.
    for y, line in ((9, "!----"), (10, "-"), (11, "!----")):
        grid.lay(y, 17, line)
    # Lower corners: a round leaves 2y-4, reads, and +3 east makes 2y+bit.
    grid.lay(9, 9, "R" + "." * 7)
    grid.lay(8, 9, "R+++")
    grid.lay(11, 9, "R" + "." * 7)
    grid.lay(10, 9, "R++++")
    # A' starts on row 2, round three R.
    grid.lay(3, 24, "RR")
    grid.lay(2, 24, "R")
    # Turn-abouts: the start passes ? at 0; the last round, index+1, turns
    # there and goes back east past - with the index.
    for a, t in ((2, 27), (0, 31)):
        grid.lay(a, t, "?-R")
        grid.lay(a + 1, t, "R")
        grid.lay(a + 2, t, "R R")
    # A lane row's tail turns north at 36+2r, up to row 0, down to row 12.
    for r in range(_LANES):
        u = 36 + 2 * r
        grid.lay(4 + r, u, "R")
        grid.lay(0, u, "RR")
        grid.lay(12, u, "+!")
        kind = next(k for k, rows in _UPPER.items() if r in rows)
        grid.lay(4 + r, 44, _UPPER_TAIL[kind])
    grid.lay(12, 0, "R")
    # B''s cells reach two columns west of its first entry.
    return 44 + 10 + 3


def _east(grid: _Cells, east: int, odd: set[int]) -> None:
    """Lay the lower tails and turn-abouts and the upper corners."""
    turns = east + 11
    for r in range(_LANES):
        kind = next(k for k, rows in _LOWER.items() if r in rows)
        fix = "+-"[r % 2] if kind == "C" and r in odd else ""
        grid.lay(4 + r, east, fix + _LOWER_TAIL[kind])
        grid.lay(4 + r, turns + 2 * r, "R")
        grid.lay(12, turns + 2 * r - 1, "+R" if r == _LANES - 1 else "+!")
    # Turned turn-abouts: round and back west, one less.
    s = turns + 2 * _LANES + 1
    for b, at in ((8, s), (10, s + 3)):
        grid.lay(b - 1, at - 2, "R-R")
        grid.lay(b, at, "R")
        grid.lay(b + 1, at - 2, "R R")
    # Upper corners: the entry's pass is zeroed below and joins at the !.
    for a, at in ((2, s + 8), (0, s + 17)):
        grid.lay(a, at - 4, "----!" + "." * 7 + "R")
        grid.lay(a + 1, at + 1, "+++    R")
        grid.lay(a + 2, at, "R      SR")


def four_quarters(table: str) -> str:
    """Return the four-quarter lookup of ``table``: every input used, n >= 5."""
    grid = _Cells()
    x0 = _west(grid)
    odd: set[int] = set()
    for move in _Placer(_quarters(table)).place():
        x = x0 + move.column
        for stream, row in move.entries:
            grid.lay(4 + row, x, "!")
            d = move.state.upper.due if stream == "U1" else move.state.lower.due
            if stream == "U1":
                # A' with its - d east, under A's column; A on rows 0 and 1.
                grid.lay(2, x, "!++")
                grid.lay(3, x, "!" + " " * (d - 1) + "-")
                grid.lay(0, x + d, "!++")
                grid.lay(1, x + d, "!-")
            elif stream == "L1":
                # B' turned, its ! at x; B's ! at x+d, its - over B''s.
                grid.lay(10, x - 1, "-!")
                grid.lay(11, x - 2, "++!")
                grid.lay(8, x, "-" + " " * (d - 1) + "!")
                grid.lay(9, x + d - 2, "++!")
        for row, cols in move.separators:
            for col in cols:
                grid.lay(4 + row, x0 + col, "+-"[row % 2])
                odd ^= {row}
    _east(grid, max(x for _, x in grid.cells) + 1, odd)
    return grid.render()
