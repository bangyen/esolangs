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
from functools import cache, lru_cache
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
    """A lane row's last entry, separator parity, owed separator, free cells.

    Only the count of free cells (at most 3) steers the placer; which columns
    they are is replayed from the chosen moves' actions.
    """

    last: str | None
    parity: int
    forced: int
    free: int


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


# A lane row's part in a move: a free cell, untouched, crossed, or an entry
# taking that many of its free cells (0 or more) as separators.
_FREE, _KEEP, _CROSS = -1, -2, -3


class _Step(NamedTuple):
    state: _State
    entries: tuple[tuple[str, int], ...]
    actions: tuple[int, ...]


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
        # Many states share a half's position; its options are worked out once.
        self._options: dict[tuple[int, _Side], list[tuple[str | None, str, _Side]]]
        self._options = {}

    def _side(self, half: int, side: _Side) -> list[tuple[str | None, str, _Side]]:
        """Half ``half``'s options: its second entry when due, else a first or none."""
        if (half, side) not in self._options:
            seqs = self.lower if half else self.upper
            self._options[half, side] = self._choices(seqs, side)
        return self._options[half, side]

    def _choices(
        self, seqs: tuple[Sequence[str], Sequence[str]], side: _Side
    ) -> list[tuple[str | None, str, _Side]]:
        first, second = min(side.first + 1, 3), min(side.second + 1, 3)
        if side.due == 1:
            return [(seqs[1][side.pair], "2", _Side(side.pair + 1, 0, first, 1))]
        idle = _Side(side.pair, max(side.due - 1, 0), first, second)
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

    def moves(self, state: _State) -> list[_Step]:
        """Every move from ``state``, best first.

        Most entries, then the half behind, the most free cells left and
        crossings that give a row its separator.
        """
        found = sorted(self._steps(state), key=lambda item: item[0])
        return [step for _, step in found]

    def _steps(
        self, state: _State
    ) -> Iterator[tuple[tuple[int, int, int, int], _Step]]:
        """Every move from ``state`` with its sort key, unsorted."""
        behind = state.upper.pair <= state.lower.pair
        lows = self._side(1, state.lower)
        for up, ustream, upper in self._side(0, state.upper):
            for low, lstream, lower in lows:
                for a, b, rows, actions, useful, slack in _bands(state.rows, up, low):
                    entries: tuple[tuple[str, int], ...] = ()
                    if a is not None:
                        entries += (("U" + ustream, a),)
                    if b is not None:
                        entries += (("L" + lstream, b),)
                    ahead = (a is not None) if behind else (b is not None)
                    key = (-len(entries), -ahead, -slack, -useful)
                    yield key, _Step(_State(upper, lower, rows), entries, actions)

    def _children(self, state: _State) -> Iterator[tuple[int, Iterator[_State]]]:
        """Each pair of options from ``state``: its entries and states after."""
        lows = self._side(1, state.lower)
        for up, _, upper in self._side(0, state.upper):
            for low, _, lower in lows:
                count = (up is not None) + (low is not None)
                found = _bands(state.rows, up, low)
                yield count, (_State(upper, lower, band[2]) for band in found)

    def lives(self, state: _State, depth: int) -> bool:
        """Whether ``depth`` more columns can follow ``state``."""
        if depth == 0 or self.done(state):
            return True
        if depth == 1:
            return self.most(state) >= 0
        return any(
            self.lives(child, depth - 1)
            for _, children in self._children(state)
            for child in children
        )

    def best(self, state: _State, depth: int) -> int:
        """The most entries ``depth`` more columns place, -1 if they cannot."""
        if depth == 0 or self.done(state):
            return 0
        if depth == 1:
            return self.most(state)
        # Two entries a column at most: a pair of options whose entries fall
        # that short of the best so far cannot pass it.
        found = -1
        for count, children in self._children(state):
            ceiling = count + 2 * (depth - 1)
            if ceiling <= found:
                continue
            for child in children:
                found = max(found, count + self.best(child, depth - 1))
                if found == ceiling:
                    break
        return found

    def most(self, state: _State) -> int:
        """The entries of ``moves(state)[0]``, -1 if none, without the band."""
        found = -1
        lows = self._side(1, state.lower)
        for up, _, _ in self._side(0, state.upper):
            for low, _, _ in lows:
                count = (up is not None) + (low is not None)
                if count > found and _fits(state.rows, up, low):
                    found = count
                    if found == 2:
                        return found
        return found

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
            _Side(0, 0, 3, 3), _Side(0, 0, 3, 3), (_Row(None, 0, 0, 0),) * _LANES
        )
        chosen: list[_Move] = []
        free: list[tuple[int, ...]] = [()] * _LANES
        while not self.done(state):
            x = len(chosen)
            # The first move of most entries in two more columns among those
            # three can follow.  One that cannot pass the best so far is not
            # tried, as max() keeps the first; nor are the lookahead's moves
            # sorted, as neither any() nor max() needs it.  Sorting every
            # move list of the lookahead, cleared each column, cost 28 lists
            # a column: n=14 generation 36-56x as long as before the route
            # (weekly run 51978953409).
            top: tuple[int, _Step] | None = None
            for m in self.moves(state):
                if top is not None and len(m.entries) + 2 * _GAIN <= top[0]:
                    break
                if not self.lives(m.state, _LOOK):
                    continue
                value = len(m.entries) + self.best(m.state, _GAIN)
                if top is None or value > top[0]:
                    top = value, m
            if top is None:
                raise AssertionError(f"no lane move at column {x}")
            step = top[1]
            chosen.append(_Move(step.state, x, step.entries, _cells(step, x, free)))
            state = step.state
        return chosen


def _band(
    rows: tuple[_Row, ...],
    upper: tuple[str | None, int | None],
    lower: tuple[str | None, int | None],
) -> Iterator[tuple[tuple[_Row, ...], tuple[int, ...], int, int]]:
    """The band after an entry's column, for each pair of crossings."""
    a, b = upper[1], lower[1]
    above = tuple(range(a if a is not None else 0))
    below = tuple(range(b + 1, _LANES)) if b is not None else ()
    # Each row's band and action without a crossing, worked out once: the
    # crossings only choose rows to cross.
    plain: list[_Row] = []
    actions: list[int] = []
    for r, row in enumerate(rows):
        if r in (a, b):
            kind, k = _take(rows, r, upper, lower)
            if k is None:
                return
            plain.append(_Row(kind, (row.parity + k) % 2, 0, 0))
            actions.append(k)
        elif r in above or r in below:
            plain.append(row)
            actions.append(_KEEP)
        else:
            plain.append(_Row(row.last, row.parity, row.forced, min(row.free + 1, 3)))
            actions.append(_FREE)
    slack = sum(row.free + 2 * row.forced for row in plain)
    for cross_up in _CROSSINGS[above]:
        for cross_low in _CROSSINGS[below]:
            forced = cross_up + cross_low
            if not forced:
                yield tuple(plain), tuple(actions), 0, slack
                continue
            new = list(plain)
            crossed = list(actions)
            useful = 0
            more = slack
            for r in forced:
                row = plain[r]
                useful += row.last is not None and not row.forced and not row.free
                more += 2 - 2 * row.forced
                new[r] = _Row(row.last, row.parity ^ 1, 1, row.free)
                crossed[r] = _CROSS
            # A crossing is drawn only to give a row its separator.
            if useful:
                yield tuple(new), tuple(crossed), useful, more


def _cells(step: _Step, x: int, free: list[tuple[int, ...]]) -> _Separators:
    """The separators ``step`` draws at column ``x``; ``free`` follows the rows."""
    seps: list[tuple[int, tuple[int, ...]]] = []
    for r, action in enumerate(step.actions):
        if action == _FREE:
            free[r] = (*free[r], x)[-3:]
        elif action == _CROSS:
            seps.append((r, (x,)))
        elif action >= 0:
            seps.append((r, free[r][len(free[r]) - action :] if action else ()))
            free[r] = ()
    return tuple(seps)


def _placings(
    up: str | None, low: str | None
) -> Iterator[tuple[int | None, int | None]]:
    """The lane rows two halves' entries may take, upper above lower."""
    for a in _UPPER[_KIND[up]] if up else (None,):
        for b in _LOWER[_KIND[low]] if low else (None,):
            if a is None or b is None or a <= b:
                yield a, b


# Bands recur: 85,096 of 150,629 calls at n=14 meet a cached one.
@lru_cache(maxsize=1 << 12)
def _bands(
    rows: tuple[_Row, ...], up: str | None, low: str | None
) -> tuple[
    tuple[int | None, int | None, tuple[_Row, ...], tuple[int, ...], int, int], ...
]:
    """Each band two halves' entries make: rows, band, actions, useful, slack."""
    return tuple(
        (a, b, *band)
        for a, b in _placings(up, low)
        for band in _band(rows, (up, a), (low, b))
    )


@lru_cache(maxsize=1 << 12)
def _fits(rows: tuple[_Row, ...], up: str | None, low: str | None) -> bool:
    """Whether two halves' entries make a move on ``rows``.

    One does wherever the entries take separators: no crossing always yields.
    """
    for a, b in _placings(up, low):
        if (a is None or _take(rows, a, (up, a), (low, b))[1] is not None) and (
            b is None or b == a or _take(rows, b, (up, a), (low, b))[1] is not None
        ):
            return True
    return False


def _take(
    rows: tuple[_Row, ...],
    r: int,
    upper: tuple[str | None, int | None],
    lower: tuple[str | None, int | None],
) -> tuple[str, int | None]:
    """Entry row ``r``'s kind and the separators it takes (None: it cannot)."""
    (up, a), (low, b) = upper, lower
    kind = "S" if a == b else "U" if r == a else "L"
    return kind, _separators(
        rows[r], kind, up if r == a else None, low if r == b else None
    )


# 791 distinct calls of 307,384 at n=14.
@cache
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
    for k in range(max(0, least - row.forced), row.free + 1):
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
