"""Levels of the quarter sweep: two columns of the table each, in five counters."""

#: ``(column q of a pair, column q+1)`` as a level modulo four.  Level ``h``
#: answers column ``b`` as whether ``h - b`` is 1 or 2 modulo four.
_GRAY = {"00": 0, "10": 1, "11": 2, "01": 3}
#: Highest level: the decoder folds four away once, so level + 1 stays under 8.
TOP = 6
#: The first counter's cell.
FIRST = 2

type _Counts = tuple[int, int, int, int, int]


def counters(first: int, second: int) -> _Counts:
    """Return the cheapest counts moving the two levels by ``first`` and ``second``.

    Cells 2 to 6 count moves by (1, 1), (0, -1), (-1, 0), (-2, 0) and (-2, 1):
    each level is one count of one sign against counts of the other, the only
    difference a clamped subtraction forms.
    """
    cross = max(0, min(second, (second - first) // 3))
    both = max(0, first + 2 * cross, second - cross)
    two, one = divmod(both - 2 * cross - first, 2)
    return both, both + cross - second, one, two, cross


def _price(counts: _Counts) -> int:
    """A count in cell c takes c + 2 characters."""
    return sum(at * count for at, count in enumerate(counts, 4))


def moves(table: str) -> list[_Counts]:
    """Return the counts reaching row 0's levels, then from each row to the next.

    A level has at most two values, and a row takes the cheapest move to one of
    each.
    """
    quarter = len(table) // 4
    columns = [table[i * quarter : (i + 1) * quarter] for i in range(4)]
    x = y = 0
    found = []
    for a, b, c, d in zip(*columns, strict=True):
        counts, x, y = min(
            (
                (counters(first - x, second - y), first, second)
                for first in range(_GRAY[a + b], TOP + 1, 4)
                for second in range(_GRAY[c + d], TOP + 1, 4)
            ),
            key=lambda move: _price(move[0]),
        )
        found.append(counts)
    return found
