"""Resource bounds for the COD generator."""

from itertools import product

from esolangs.generation.reachable import all_row_bounds
from esolangs.languages.cod.generator import (
    _RISES,
    _TAP,
    _WIRE,
    _Block,
    _Feed,
    _layout,
)

_FEEDS: tuple[_Feed, _Feed] = ("row", "wire")


def source_terms(_: int, program: str) -> dict[str, int]:
    """C and H: the program's columns and rows."""
    rows = program.split("\n")
    return {"C": len(rows[0]), "H": len(rows)}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the bits of the live cods and the cursor, over every row."""
    return {"W": all_row_bounds("COD", program, n)[1]}


def area(n: int, _: str = "") -> int:
    """Cells no program of ``n`` inputs exceeds."""
    return min(
        (_columns(n, cut, rise) + 3) * (_WIRE + 2 + rise)
        for cut in range(min(3, max(1, n - 1)))
        for rise in _RISES
    )


def _columns(n: int, cut: int, rise: int) -> int:
    """Columns covering every table drawn with ``cut`` and ``rise``.

    Every node of the full tree is charged, its arms sending the largest
    labels there are, and then every shared block, for the worst number of
    them.  A constant block or an ignored read is narrower than the nodes it
    stands for.
    """
    if not cut:
        return _answering(n, n + 2, rise)
    return max(
        _sharing(n, cut, count, rise) for count in range(1, (1 << (1 << cut)) + 1)
    )


def _width(block: _Block, rise: int) -> int:
    """The block's columns, for its worst offsets at either end."""
    enters = [block.enter]
    if block.feed == "row":
        # Its parent's join, which the codes passing the parent place.
        enters = [
            block._replace(least=least).rest(block.code)
            for least in {1, block.least, block.code + 1, block.code + 2}
        ]
    return max(
        _layout(block._replace(enter=enter, leave=leave), rise).width
        for enter in enters
        for leave in {block.leave, _TAP}
    )


def _answering(height: int, code: int, rise: int) -> int:
    """Columns of a full tree, reached by ``code``, that sends its answers."""
    total = 0
    for h in range(height, 0, -1):
        at = h + 2
        arms = (2, 2) if h == 1 else (at - 1, None)
        if h == height:
            # The root is charged a tap it does not have.
            total += _width(_Block(code, "wire", *arms), rise)
            continue
        pair = sum(_width(_Block(at, feed, *arms), rise) for feed in _FEEDS)
        total += (1 << (height - h)) // 2 * pair
    return total


def _sharing(n: int, cut: int, count: int, rise: int) -> int:
    """Columns of a full tree over ``count`` shared blocks, and of those."""
    levels = n - cut - 1
    kept = min(levels, count.bit_length())
    start = max(kept, cut + 1) + 1
    last = start + count - 1

    def code(level: int) -> int:
        return level if level <= kept else level - kept + last

    total = 0
    for level in range(levels + 1, 0, -1):
        at = code(level)
        upper = at >= start
        # A join rests at half its label, so the largest pair is not the widest.
        labels = range(start, last + 1)
        arms: list[tuple[int, int | None]] = (
            [(code(level - 1), None)] if level > 1 else list(product(labels, labels))
        )
        nodes = 1 << (levels + 1 - level)
        for feed in _FEEDS:
            block = _Block(
                at,
                feed,
                0,
                None,
                enter=-kept,
                leave=-kept,
                kills=tuple(range(start, at)),
                least=start if upper else at + (feed == "wire"),
            )
            widest = max(
                _width(block._replace(south=south, east=east), rise)
                for south, east in arms
            )
            # The root is charged a tap it does not have.
            share = nodes // 2 if nodes > 1 else int(feed == "wire")
            total += share * widest
    return total + sum(_answering(cut, start + i, rise) for i in range(count))
