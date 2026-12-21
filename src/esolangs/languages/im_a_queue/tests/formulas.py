"""What the layouts cost, fixed by the number of inputs."""

from typing import NamedTuple


class _Split(NamedTuple):
    """A layout's characters but its words', its removals and longest queue."""

    fixed: int
    removals: int
    longest: int


def _splits(n: int) -> list[_Split]:
    """Return every number of rows, realigned by zeros and by ones."""
    size = 1 << n
    splits = [_Split(4 * size + 3 * n + 4, 2 * size + n + 2, 2 * size)]
    for high in range(1, n):
        rows, width = 1 << high, size >> high
        longest = rows + 2 * width - 1
        ends = 4 * width + 3 * n
        splits += [
            _Split(rows * (rows + 2) + ends + 4, rows + 2 * width + n + 2, longest),
            _Split(
                11 * rows + ends - 4,
                3 * rows + 2 * width + n,
                max(longest, 3 * rows + width - 2),
            ),
        ]
    return splits


def row_terms(n: int, _source: str) -> dict[str, int]:
    """Return G rows of W entries, the split of the largest source."""
    rows = 1 << (n - 1) // 2
    return {"G": rows, "W": (1 << n) // rows}


def execution_terms(n: int, _source: str) -> dict[str, int]:
    """Return S, the largest size, and D, the most removals under it.

    A split ships at S characters or fewer, one entry of a word included.  A
    guarded pick takes three more, one of them a removal.
    """
    splits = _splits(n)
    size = min(split.fixed for split in splits) + 2 * (1 << n)
    removals = [s.removals + (s.fixed + 5 <= size) for s in splits if s.fixed < size]
    return {"S": size, "D": max(removals)}


def workspace_terms(n: int, source: str) -> dict[str, int]:
    """Return those and Q, the longest queue of a split under that size."""
    terms = execution_terms(n, source)
    longest = max(s.longest for s in _splits(n) if s.fixed < terms["S"])
    return terms | {"Q": longest}
