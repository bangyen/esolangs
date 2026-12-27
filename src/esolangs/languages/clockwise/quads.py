"""Clockwise's quads lookup: four quarters, a countdown entry for four answers.

As :mod:`quarters`, but the ring indexes all inputs but the last two (x, y).
Rows: A on 0 and 1, A' on 2 and 3, the upper band on 4, eight lanes on 5 to
12, the lower band on 13, B on 14 and 15, B' on 16 and 17, home on 18.  A
descent crosses its band at a ``.`` (offset 1: it reads x's bit 0, a 0) or a
blank (offset 0) and turns into its lane.  Each half maps the 16 functions of
(x, y) onto 8 lanes and 2 offsets.  A lane's router, one row with no branch,
leaves acc 2x+y at offset 0 and 4+2(x+y) at offset 1, so offset 1 holds the
8 symmetric functions; a ``!``/``-`` chain catches the values whose answer
differs from the fall-through's, and each exit sets its answer by the order
of ``;+`` or ``+;`` on its way to its half's ``?S`` bus.
"""

from collections.abc import Sequence
from functools import lru_cache
from typing import NamedTuple

_LANES = 8
_A0, _A1, _AP0, _AP1, _BAND_U, _LANE0 = 0, 1, 2, 3, 4, 5
_BAND_L, _B0, _B1, _BP0, _BP1, _HOME = 13, 14, 15, 16, 17, 18
_ROWS = 19
_DIGIT = "S;+;;+;;;S"
# The router in travel order: S, then 14 reads with a + after reads 0, 5, 6,
# 7 and 12 (the shortest such row, found once over read/+ strings).
_READ = "S" + ".+.....+.+.+.....+."
_VAL0 = {"00": 0, "01": 1, "10": 2, "11": 3}
_VAL1 = {"00": 4, "01": 6, "10": 6, "11": 8}
# A lane's (offset 0, offset 1) functions of (x, y), answers for 00 01 10 11:
# each non-symmetric function paired with a symmetric one, short chains.
_PAIRS = (
    ("0100", "0000"),
    ("1011", "1111"),
    ("0101", "0111"),
    ("1010", "1000"),
    ("0010", "0110"),
    ("1101", "1001"),
    ("0011", "0001"),
    ("1100", "1110"),
)
_XY = ("00", "01", "10", "11")
_SLOT = {
    f: (lane, offset) for lane, fs in enumerate(_PAIRS) for offset, f in enumerate(fs)
}
_OUT = {"0": ";+", "1": "+;"}  # the cells an exit passes: acc 1 either way
# A second entry waits at most two columns; a move is taken only if three more
# can follow it, the most entries in the next column picking among those.
_LOOK = 3


class _Side(NamedTuple):
    """A half's next quad, wait for its second entry, columns since each's last."""

    pair: int
    due: int
    first: int
    second: int


type _State = tuple[_Side, _Side, tuple[str | None, ...], tuple[int, ...]]
type _Choice = tuple[str | None, str, _Side]
type _Entry = tuple[str | None, str, int | None, _Side]


class _Move(NamedTuple):
    key: tuple[int, bool]
    state: _State
    upper: _Entry
    lower: _Entry
    rows: dict[int, str]


def _owes(last: str | None, entry: str) -> bool:
    """Whether a lane row's entry needs a separator after its last one."""
    return last is not None and (entry in "US" or last in "LS")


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
        grid = [[" "] * width for _ in range(_ROWS)]
        for (y, x), char in self.cells.items():
            grid[y][x] = char
        return "\n".join("".join(row).rstrip() for row in grid)


class _Placer:
    """Place the four countdowns' entries west to east, first fit, lookahead 3."""

    def __init__(self, quarters: Sequence[Sequence[str]]) -> None:
        self.upper = quarters[0], quarters[1]
        self.lower = quarters[2], quarters[3]
        self.pairs = len(quarters[0])
        self.lives = lru_cache(maxsize=1 << 16)(self._lives)

    def _choices(self, half: int, side: _Side) -> tuple[_Choice, ...]:
        seqs = self.lower if half else self.upper
        first, second = min(side.first + 1, 3), min(side.second + 1, 3)
        if side.due == 1:
            return ((seqs[1][side.pair], "2", _Side(side.pair + 1, 0, first, 1)),)
        idle = _Side(side.pair, max(side.due - 1, 0), first, second)
        if side.due:
            return ((None, "", idle),)
        found: list[_Choice] = []
        if side.pair < self.pairs and side.first >= 3:
            found += [
                (seqs[0][side.pair], "1", _Side(side.pair, d, 1, second))
                for d in (1, 2)
                if side.second + d >= 3
            ]
        return (*found, (None, "", idle))

    def moves(self, state: _State) -> list[_Move]:
        """Every move from ``state``: most entries first, then the half behind."""
        su, sl, last, free = state
        out: list[_Move] = []
        behind = su.pair <= sl.pair
        for fu, uu, nu in self._choices(0, su):
            for fl, ll, nl in self._choices(1, sl):
                a = _SLOT[fu][0] if fu else None
                b = _SLOT[fl][0] if fl else None
                if a is not None and b is not None and a > b:
                    continue
                rows: dict[int, str] = {}
                if a is not None:
                    rows[a] = "S" if a == b else "U"
                if b is not None and b != a:
                    rows[b] = "L"
                # Two entries a row need a separator between them, from a free cell.
                if any(_owes(last[r], t) and not free[r] for r, t in rows.items()):
                    continue
                nlast, nfree = list(last), list(free)
                for r in range(_LANES):
                    if r in rows:
                        nlast[r], nfree[r] = rows[r], 0
                    elif not ((a is not None and r < a) or (b is not None and r > b)):
                        nfree[r] = 1
                key = (
                    (fu is not None) + (fl is not None),
                    (fu if behind else fl) is not None,
                )
                out.append(
                    _Move(
                        key,
                        (nu, nl, tuple(nlast), tuple(nfree)),
                        (fu, uu, a, nu),
                        (fl, ll, b, nl),
                        rows,
                    )
                )
        out.sort(key=lambda m: m.key, reverse=True)
        return out

    def done(self, state: _State) -> bool:
        su, sl = state[0], state[1]
        return su.pair == sl.pair == self.pairs and not su.due and not sl.due

    def _lives(self, state: _State, depth: int) -> bool:
        if depth == 0 or self.done(state):
            return True
        return any(self.lives(m.state, depth - 1) for m in self.moves(state))

    def place(self) -> list[_Move]:
        state: _State = (
            _Side(0, 0, 3, 3),
            _Side(0, 0, 3, 3),
            (None,) * _LANES,
            (0,) * _LANES,
        )
        chosen: list[_Move] = []
        while not self.done(state):
            pick: tuple[int, _Move] | None = None
            for move in self.moves(state):
                if pick is not None and move.key[0] < pick[1].key[0]:
                    break
                if self.lives(move.state, _LOOK):
                    after = max(
                        (
                            m.key[0]
                            for m in self.moves(move.state)
                            if self.lives(m.state, _LOOK - 1)
                        ),
                        default=0,
                    )
                    if pick is None or move.key[0] + after > pick[0]:
                        pick = (move.key[0] + after, move)
            if pick is None:
                raise AssertionError(f"stuck at column {len(chosen)}")
            chosen.append(pick[1])
            state = pick[1].state
        return chosen


def _chain(lane: int) -> tuple[str, str]:
    """The lane's cells after the router, and its fall-through answer.

    A ``!`` catches acc 0 after so many ``-``; the rest fall through ``SR``.
    """
    f, g = _PAIRS[lane]
    vals = {_VAL0[k]: f[i] for i, k in enumerate(_XY)}
    vals |= {_VAL1[k]: g[i] for i, k in enumerate(_XY)}
    best: tuple[int, str, str] | None = None
    for fall in "01":
        caught = sorted(v for v, o in vals.items() if o != fall)
        top = caught[-1] if caught else -1
        cells = "".join(
            ("!" if k in caught else "") + ("-" if k < top else "")
            for k in range(top + 1)
        )
        cand = (len(cells) + 2, cells + "SR", fall)
        best = cand if best is None or cand < best else best
    assert best is not None
    return best[1], best[2]


def _exits(cells: str, fall: str) -> list[tuple[int, str]]:
    """Each exit's offset in travel order and its answer."""
    other = "1" if fall == "0" else "0"
    return [(i, other if c == "!" else fall) for i, c in enumerate(cells) if c in "!R"]


def _west(grid: _Cells) -> int:
    """Lay the start, corners, turn-abouts and upper routers; return x0."""
    grid.lay(0, 0, _DIGIT + "." * 7 + "!" + "." * 7 + "!S")
    for y in range(1, 8):
        grid.lay(y, 17, ".")
    for y, line in ((_B1, "!----"), (_BP0, "-"), (_BP1, "!----")):
        grid.lay(y, 17, line)
    grid.lay(_B1, 9, "R" + "." * 7)
    grid.lay(_B0, 9, "R+++")
    grid.lay(_BP1, 9, "R" + "." * 7)
    grid.lay(_BP0, 9, "R++++")
    grid.lay(3, 24, "RR")
    grid.lay(2, 24, "R")
    for a, t in ((2, 27), (0, 31)):
        grid.lay(a, t, "?-R")
        grid.lay(a + 1, t, "R")
        grid.lay(a + 2, t, "R R")
    grid.lay(_HOME, 0, "R")
    # Upper routers heading west, lane 7 westmost; exits climb to row 0's bus.
    joins = []
    left = 35
    east_end = left
    for lane in range(_LANES - 1, -1, -1):
        cells, fall = _chain(lane)
        line = _READ + cells
        row = _LANE0 + lane
        grid.lay(row, left, line[::-1])
        east_end = left + len(line) - 1
        for i, answer in _exits(cells, fall):
            x = east_end - len(_READ) - i
            grid.lay(_BAND_U, x, _OUT[answer][0])
            grid.lay(_AP0, x, _OUT[answer][1])
            joins.append(x)
        left += len(cells) + 1
    joins.sort()
    for j, x in enumerate(joins):
        grid.lay(0, x, ("R" if j == 0 else "?") + "S")
    corner = east_end + 1
    assert corner > joins[-1] + 1
    grid.lay(0, corner, "R")
    grid.lay(_HOME, corner, "!+")
    return corner + 3  # the lower countdowns reach two columns west of their descent


def _east(grid: _Cells, east_x: int) -> None:
    """Lay the east turn-abouts and the lower routers."""
    s = east_x + 4
    for b, at in ((_B0, s), (_BP0, s + 3)):
        grid.lay(b - 1, at - 2, "R-R")
        grid.lay(b, at, "R")
        grid.lay(b + 1, at - 2, "R R")
    for a, at in ((2, s + 8), (0, s + 17)):
        grid.lay(a, at - 4, "----!" + "." * 7 + "R")
        grid.lay(a + 1, at + 1, "+++    R")
        grid.lay(a + 2, at, "R      SR")
    # Lower routers heading east, lane 7 westmost; exits drop to the home bus.
    joins = []
    left = s + 27
    for lane in range(_LANES - 1, -1, -1):
        cells, fall = _chain(lane)
        row = _LANE0 + lane
        grid.lay(row, left, _READ + cells)
        for i, answer in _exits(cells, fall):
            x = left + len(_READ) + i
            grid.lay(_BAND_L, x, _OUT[answer][0])
            grid.lay(_B0, x, _OUT[answer][1])
            joins.append(x)
        left += len(cells) + 1
    joins.sort(reverse=True)
    for j, x in enumerate(joins):
        grid.lay(_HOME, x - 1, "S" + ("R" if j == 0 else "?"))


def _quads(table: str) -> list[list[str]]:
    q = len(table) // 4
    parts = [
        [table[at : at + 4] for at in range(k * q, (k + 1) * q, 4)] for k in range(4)
    ]
    return [parts[2], parts[3], parts[1][::-1], parts[0][::-1]]


def quads(table: str) -> str:
    """Return the quads lookup of ``table``: every input used, n >= 6."""
    grid = _Cells()
    x0 = _west(grid)
    last: dict[int, str | None] = dict.fromkeys(range(_LANES))
    free: dict[int, int | None] = dict.fromkeys(range(_LANES))
    for column, move in enumerate(_Placer(_quads(table)).place()):
        x = x0 + column
        (fu, us, a, nu), (fl, ls, b, nl) = move.upper, move.lower
        for r, t in move.rows.items():
            if _owes(last[r], t):
                spare = free[r]
                assert spare is not None
                grid.lay(_LANE0 + r, spare, "+")
            grid.lay(_LANE0 + r, x, "!")
            last[r], free[r] = t, None
        for r in range(_LANES):
            if r not in move.rows and not (
                (a is not None and r < a) or (b is not None and r > b)
            ):
                free[r] = x
        if fu is not None:
            if _SLOT[fu][1]:
                grid.lay(_BAND_U, x, ".")
            if us == "1":
                d = nu.due
                grid.lay(_AP0, x, "!++")
                grid.lay(_AP1, x, "!" + " " * (d - 1) + "-")
                grid.lay(_A0, x + d, "!++")
                grid.lay(_A1, x + d, "!-")
        if fl is not None:
            if _SLOT[fl][1]:
                grid.lay(_BAND_L, x, ".")
            if ls == "1":
                d = nl.due
                grid.lay(_BP0, x - 1, "-!")
                grid.lay(_BP1, x - 2, "++!")
                grid.lay(_B0, x, "-" + " " * (d - 1) + "!")
                grid.lay(_B1, x + d - 2, "++!")
    _east(grid, max(x for _, x in grid.cells) + 1)
    return grid.render()
