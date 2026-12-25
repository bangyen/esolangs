"""Levels of the quarter sweep: two columns of the table each, in seven counters."""

from functools import cache
from itertools import combinations_with_replacement, pairwise, product

#: ``(column q of a pair, column q+1)`` as a level modulo four.  Level ``h``
#: answers column ``b`` as whether ``h - b`` is 1 or 2 modulo four.
_GRAY = {"00": 0, "10": 1, "11": 2, "01": 3}
#: Highest level: the decoder folds eight away, then four, so it stays under 15.
TOP = 11
#: The first counter's cell.
FIRST = 2
#: What a count in each cell adds to the two levels.  A clamped subtraction
#: takes the rest from one cell, so the first level has one count up and the
#: second one down, each by one.  The others take the first down or the second up
#: by at most two: the five smallest in all, those that move the first more ahead
#: (three to eight priced; random n=12 tables are shortest at five).
COUNTS = (
    (0, -1),
    (1, 1),
    *sorted(
        ((-down, up) for down, up in product(range(3), repeat=2) if down or up),
        key=lambda move: (move[1] - move[0], move[0]),
    )[:5],
)
#: The most counts tried in a row.
_MOST = 5

type _Counts = tuple[int, ...]


@cache
def _cheapest() -> dict[tuple[int, int], tuple[int, _Counts]]:
    """Return the price and counts of each move of the levels.

    A count in cell c takes c + 2 characters.
    """
    found: dict[tuple[int, int], tuple[int, _Counts]] = {}
    for size in range(_MOST + 1):
        for cells in combinations_with_replacement(range(len(COUNTS)), size):
            move = (sum(COUNTS[c][0] for c in cells), sum(COUNTS[c][1] for c in cells))
            price = sum(cells) + (FIRST + 2) * size
            if move not in found or price < found[move][0]:
                found[move] = price, tuple(map(cells.count, range(len(COUNTS))))
    return found


def moves(table: str) -> list[_Counts]:
    """Return the counts reaching row 0's levels, then from each row to the next.

    A level has at most three values, and the rows take the cheapest path.
    """
    cheapest = _cheapest()
    quarter = len(table) // 4
    columns = [table[i * quarter : (i + 1) * quarter] for i in range(4)]
    paths = {(0, 0): 0}
    steps: list[dict[tuple[int, int], tuple[int, int]]] = []
    for a, b, c, d in zip(*columns, strict=True):
        ends = product(range(_GRAY[c + d], TOP + 1, 4), range(_GRAY[a + b], TOP + 1, 4))
        after = {}
        step = {}
        for x, y in ends:
            ways = [
                (price + cheapest[x - u, y - v][0], (u, v))
                for (u, v), price in paths.items()
                if (x - u, y - v) in cheapest
            ]
            if ways:
                after[x, y], step[x, y] = min(ways)
        paths = after
        steps.append(step)
    at = min(paths, key=paths.__getitem__)
    found = []
    for step in reversed(steps):
        before = step[at]
        found.append(cheapest[at[0] - before[0], at[1] - before[1]][1])
        at = before
    return found[::-1]


def hosted(rows: list[_Counts]) -> list[tuple[_Counts, _Counts]]:
    """Split each row's counts into those that read cell 0 and those that need not.

    A count that skips the read also counts for the row before, whose sweep is
    one round from its end when it runs; for rows further back the reading counts
    of its cell take it off again, one each at least.  So it stands for a count of
    the row before, where its own row has a reading count left to host it.
    """
    empty = (0,) * len(COUNTS)
    early = [empty]
    for before, after in pairwise(rows):
        spare = map(int.__sub__, before, early[-1])
        early.append(tuple(map(min, spare, after)))
    moved = [*early[1:], empty]
    return [
        (tuple(map(int.__sub__, counts, gone)), free)
        for counts, gone, free in zip(rows, moved, early, strict=True)
    ]
