"""Fill each continuation stack with distinct subtables at each height."""

from collections.abc import Iterator
from itertools import islice

from esolangs.languages.stackflow.proof_formulas import level_caps


def _pairs(count: int, parents: int) -> Iterator[tuple[int, int]]:
    # Complete cyclic shifts use each name equally on both sides. Reserve
    # a shift for the partial cycle that spreads its two ends furthest.
    full, rest = divmod(min(parents, count * count), count)
    partial = rest or 0
    shifts = (s % count for s in range(1, count + 1))
    for shift in islice((s for s in shifts if not rest or s != partial), full):
        for i in range(count):
            yield i, (i + shift) % count
    for i in range(rest):
        yield i, (i + partial) % count
    for bit in (count, count + 1):
        for i in range(count):
            yield i, bit
            yield bit, i
    yield count, count + 1
    yield count + 1, count


def resource_tables(n: int) -> tuple[str]:
    """Cover both sides cyclically, then fill with distinct ordered pairs."""
    caps = level_caps(n)
    children = ["01", "10"][: caps[0]]
    for parents in caps[1:]:
        count = len(children)
        rows = len(children[0])
        children.extend(("0" * rows, "1" * rows))
        cover = islice(_pairs(count, parents), parents)
        children = [
            "".join(x + y for x, y in zip(children[a], children[b], strict=True))
            for a, b in cover
        ]
    return (children[0],)
