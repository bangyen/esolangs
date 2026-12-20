"""Levels of the quarter sweep: two columns of the table each, in five counters."""

from functools import cache

#: ``(column q of a pair, column q+1)`` as a level modulo four.  Level ``h``
#: answers column ``b`` as whether ``h - b`` is 1 or 2 modulo four.
GRAY = {"00": 0, "10": 1, "11": 2, "01": 3}
#: Highest level: the decoder folds four away once, so level + 1 stays under 8.
TOP = 6
#: The first counter's cell.
FIRST = 2


@cache
def counters(first: int, second: int) -> tuple[int, ...]:
    """The cheapest counts moving the two levels by ``first`` and ``second``.

    Cells 2 to 6 count moves by (1, 1), (0, -1), (-1, 0), (-2, 0) and (-2, 1):
    each level is one count of one sign against counts of the other, the only
    difference a clamped subtraction forms.
    """
    best: tuple[int, ...] = ()
    price = 0
    for both in range(2 * TOP + 1):
        for cross in range(TOP + 1):
            down = both + cross - second
            rest = both - 2 * cross - first
            if down < 0 or rest < 0:
                continue
            counts = (both, down, rest % 2, rest // 2, cross)
            cost = sum((i + 4) * count for i, count in enumerate(counts))
            if not best or cost < price:
                best, price = counts, cost
    return best


def move_cost(first: int, second: int) -> int:
    """Price a move's events: a count in cell c takes c + 2 characters."""
    return sum((i + 4) * count for i, count in enumerate(counters(first, second)))


def moves(table: str) -> list[tuple[int, ...]]:
    """Return the counts reaching row 0's levels, then from each row to the next.

    A level has at most two values, so a row has at most four states.
    """
    quarter = len(table) // 4
    columns = [table[i * quarter : (i + 1) * quarter] for i in range(4)]
    states = {(0, 0): 0}
    back = []
    for a, b, c, d in zip(*columns, strict=True):
        following: dict[tuple[int, int], int] = {}
        origin = {}
        for first in range(GRAY[a + b], TOP + 1, 4):
            for second in range(GRAY[c + d], TOP + 1, 4):
                level = first, second
                following[level], origin[level] = min(
                    (cost + move_cost(first - x, second - y), (x, y))
                    for (x, y), cost in states.items()
                )
        states = following
        back.append(origin)
    level = min(states, key=lambda state: (states[state], state))
    path = []
    for origin in reversed(back):
        before = origin[level]
        path.append(counters(level[0] - before[0], level[1] - before[1]))
        level = before
    return path[::-1]
