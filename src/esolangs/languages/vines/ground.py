r"""Vines writer pairs on the ground, each addressed by one sown feeder digit.

Pair 0 is the ground's pair of the other layouts: up from the first cell in
column 0 and down from the last in column 1.  Pair ``j`` from 1 on stands in
columns ``2j + 1`` and ``2j + 2``: an ``F`` seed whose vine climbs ``^``, ``b``
and ``d`` to its start cell beside a feeder seed, a hex digit sown at once,
whose vine feeds every ``^`` and ends in the last.  A feeder beside a pair
branches into each ``^`` it feeds: the seed is duplicated (page line 134) and
the copy at the ``^`` vanishes (line 283); no vine goes on through a ``^``
unbranched.  So the next pair branches a row clear of it.  The feeder may flip
by ``o`` between nudges, so one digit and its flip address two cells.  Then the
writer parts, up in its column and down by ``\`` in column ``2j``, the dead
feeder column of the pair before.  The reader block stands right of them all.

The spellings are the least rows to each start cell, over a fixed list of four
options raced (the feeder's ``o`` flips and the ``b``/``d`` units, each on or
off), so no option lengthens a program.  Where a bound on every drawing's area
(:func:`_loses`) already exceeds the other layouts' least, none is drawn: from
about 13 inputs on, as a cell takes a row or two and the thirds take fewer.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Sequence
from functools import cache

type _Grid = dict[tuple[int, int], str]
#: A start cell's spelling: its last row, its feeder's last ``^`` row, and the
#: writer's and feeder's characters from row 2.
type _Spelling = tuple[int, int, str, str]
#: A pair: its start cell, the cells down to ``low`` and up to ``high``, and the
#: row it parts at.
type _Pair = tuple[int, int, int, int]

#: The most rows a spelling may take, the stem's included: a fixed bound.
_ROWS = 9
#: The rows a pair parts above the last pair's last ``^``, where that feeder
#: ends: on that row it would grow into the ``\`` too.
_CLEARANCE = 1


def _climb(cells: Sequence[int], step: str) -> str:
    """Return the climb writing ``cells``: a vine's value at 1, its flip at -1."""
    code, sign = [], 1
    for cell in cells:
        code.append(step + ("o" * (cell != sign) + "@" if cell else ""))
        sign = cell or sign
    return "".join(code).rstrip(step)


@cache
def _spellings(size: int, spelling: tuple[bool, bool]) -> dict[int, _Spelling]:
    """Return the least rows to each start cell below ``size``, by layers.

    A layer holds each pointer and feeder value the alive feeder can reach; a
    ``^`` may end the feeder there.  Units after the last nudge come last.
    ``spelling`` says whether the feeder may flip and the climb take units.
    """
    flips, units = spelling
    best: dict[int, tuple[int, int, str, str]] = {0: (1, 0, "", "")}
    layer = {(0, value): ("", "") for value in range(16)}
    seen = set(layer)
    for row in range(2, _ROWS + 1):
        after = {}
        for (pointer, value), (writer, feeder) in layer.items():
            for flip in (False, True) if flips else (False,):
                fed = value ^ 15 if flip else value
                steps = [("^", pointer * 16 + value)]
                if units:
                    steps += [("b", pointer + 1), ("d", pointer - 1)]
                if flips:
                    steps.append(("|", pointer))
                for ch, to in steps:
                    if not 0 <= to < size:
                        continue
                    if ch == "^" and (to not in best or (row, row) < best[to][:2]):
                        best[to] = row, row, writer + "^", feeder
                    if (to, fed) not in seen:
                        seen.add((to, fed))
                        after[to, fed] = writer + ch, feeder + "o|"[not flip]
        layer = after
    if units:
        extra: dict[int, _Spelling] = {}
        for to, (last, nudge, writer, feeder) in best.items():
            for unit in range(-8, 9):
                cell = to + unit
                if unit == 0 or not 0 <= cell < size:
                    continue
                spelt = "b" * unit if unit > 0 else "d" * -unit
                found = (last + abs(unit), nudge, writer + spelt, feeder)
                held = best.get(cell) or extra.get(cell)
                if held is None or found[:2] < held[:2]:
                    extra[cell] = found
        for cell, found in extra.items():
            if cell not in best or found[:2] < best[cell][:2]:
                best[cell] = found
    return best


def _seeds(writer: str, feeder: str, size: int) -> dict[int, int]:
    """Return the least feeder digit reaching each pointer by these rows."""
    reached: dict[int, int] = {}
    for seed in range(16):
        pointer, value = 0, seed
        for at, ch in enumerate(writer):
            if ch == "^":
                pointer = pointer * 16 + value
                if pointer >= size:
                    break
            pointer += (ch == "b") - (ch == "d")
            if feeder[at : at + 1] == "o":
                value ^= 15
        else:
            if 0 <= pointer < size:
                reached.setdefault(pointer, seed)
    return reached


def _prefix(cells: Sequence[int]) -> tuple[list[int], list[int]]:
    """Return the rows a climb takes to each cell, and the zeros from each."""
    rows = [0]
    for cell in cells:
        rows.append(rows[-1] + 1 + (1 if cell else 0))
    zeros = [0] * (len(cells) + 1)
    for at in reversed(range(len(cells))):
        zeros[at] = zeros[at + 1] + 1 if cells[at] == 0 else 0
    return rows, zeros


def _plan(
    cells: Sequence[int],
    height: int,
    spelt: dict[int, _Spelling],
    starts: list[int],
    prefix: tuple[list[int], list[int]],
) -> tuple[list[_Pair], int] | None:
    """Return the pairs of ``height`` rows, greedily, and pair 0's lowest cell down.

    Each next pair takes the start cell that reaches highest from where the
    last ended.
    """
    size = len(cells)
    rows, zeros = prefix

    def down(low: int, start: int) -> int:
        return rows[start] - rows[low] - min(zeros[low], start - low)

    def reach(start: int, room: int) -> int:
        if room < 0:
            return start
        high = min(max(bisect_right(rows, rows[start] + room + 1) - 1, start), size)
        return min(high + zeros[high] if high < size else high, size)

    # Pair 0's down from the last cell covers [floor, size) in rows 1 .. height-1.
    lo, hi = 0, size
    while lo < hi:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if down(mid, size) <= height - 1 else (mid + 1, hi)
    floor = lo
    low = reach(0, height - 1)
    pairs = [(0, 0, low, 1)]
    nudge = 0
    while low < floor:
        best = None
        for at in range(bisect_right(starts, low - 1), len(starts)):
            start = starts[at]
            if start > floor:
                break
            # A row clear of the last pair's last ^, where its feeder ends.
            parts = max(spelt[start][0] + 1, nudge + _CLEARANCE, 2)
            fall = down(low, start) if start > low else 0
            if fall + 4 > height:
                break
            if fall and parts + 1 + fall > height - 1:
                continue
            high = min(reach(start, height - parts), floor)
            if high > low and (best is None or high > best[0]):
                best = high, start, parts
        if best is None:
            return None
        high, start, parts = best
        pairs.append((start, low, high, parts))
        nudge = spelt[start][1]
        low = high
        if len(pairs) > 600:
            return None
    return pairs, floor


def _loses(
    cells: Sequence[int],
    prefix: tuple[list[int], list[int]],
    tall: int,
    wide: int,
    cap: int,
) -> bool:
    """Say whether every drawing of ground pairs takes more area than ``cap``.

    In a drawing ``h`` rows high pair 0 climbs in rows 1 to ``h - 1``, and each
    next pair parts at row 2 or later, up in ``h - 2`` rows and down in ``h - 4``.
    A climb takes a row a cell and one more a write, its zeros at the far end
    free, so a pair from ``low`` writes no cell whose rows pass ``rows[low]``,
    its zeros after, and ``2h - 5`` more.  The pairs needed fall as ``h`` grows:
    heights ``h`` to ``top`` take at least ``h`` rows and the pairs of ``top``,
    with the block's ``wide`` columns and one more beside them.
    """
    rows, zeros = prefix
    size = len(cells)

    def ahead(top: int) -> int:
        """The cell after the last one whose rows reach ``top``, and its zeros."""
        last = bisect_right(rows, top) - 1
        return last + zeros[last] if last < size else size

    def pairs(h: int) -> int:
        low = ahead(h)
        # Pair 0's down climbs in h - 1 rows from the last cell.
        floor = bisect_left(
            range(size + 1), rows[size] - h + 1, key=lambda at: rows[at] + zeros[at]
        )
        count = 1
        while low < floor:
            low = ahead(rows[low] + zeros[low] + 2 * h - 5)
            count += 1
        return count

    h = tall
    while h * (3 + wide) <= cap:
        top = h + max(1, h // 16)
        if h * (2 * pairs(top) + 1 + wide) <= cap:
            return False
        h = top + 1
    return True


def _draw(
    cells: Sequence[int],
    pairs: list[_Pair],
    floor: int,
    spelt: dict[int, _Spelling],
) -> _Grid:
    """Draw the pairs from column 0, the first two the ground's pair."""
    grid: _Grid = {}

    def put(row: int, col: int, ch: str) -> None:
        assert (row, col) not in grid
        grid[row, col] = ch

    size = len(cells)
    put(0, 0, "F")
    for row, ch in enumerate(_climb(cells[: pairs[0][2]], "b").removeprefix("b"), 1):
        put(row, 0, ch)
    if down := _climb(cells[floor:][::-1], "d"):
        put(0, 1, "F")
        for row, ch in enumerate(down, 1):
            put(row, 1, ch)
    for j, (start, low, high, least) in enumerate(pairs[1:], 1):
        parts = least
        col = 2 * j + 1
        _, nudge, writer, feeder = spelt[start]
        put(0, col, "F")
        put(1, col, "|")
        if writer:
            seed = _seeds(writer, feeder, size)[start]
            if "^" in writer:
                put(0, col + 1, f"{seed:X}")
                put(1, col + 1, "|")
                for row in range(2, nudge):
                    put(row, col + 1, feeder[row - 2])
            for row, ch in enumerate(writer, 2):
                put(row, col, ch)
        up = _climb(cells[start:high], "b").removeprefix("b")
        down = _climb(cells[low:start][::-1], "d") if start > low else ""
        if down:
            # The ``\`` leaves going ``\``: a steered character left of it on
            # the next row would take it in, and its own column must be clear.
            while (
                grid.get((parts + 1, col - 2), " ") in "oO@*"
                or (parts, col - 1) in grid
                or (parts + 1, col - 1) in grid
            ):
                parts += 1
        for row in range(len(writer) + 2, parts):
            put(row, col, "|")
        for row, ch in enumerate(up, parts):
            put(row, col, ch)
        if down:
            put(parts, col - 1, "\\")
            put(parts + 1, col - 1, "|")
            for row, ch in enumerate(down, parts + 2):
                put(row, col - 1, ch)
    return grid


def ground(
    block: _Grid,
    inputs: list[int],
    cells: Sequence[int],
    spelling: tuple[bool, bool],
    cap: int | None = None,
) -> tuple[_Grid, list[int]] | None:
    """Stand the ground pairs left of the reader ``block``, of the least area.

    The block's first column is 3, as the other layouts draw it.  None if no
    drawing can take less area than ``cap``, which another layout takes.
    """
    prefix = _prefix(cells)
    tall = max(r for r, _ in block) + 1
    wide = max(c for _, c in block) - 2
    # Below four rows a pair has no room to part, and the bound none to hold.
    if cap is not None and tall >= 4 and _loses(cells, prefix, tall, wide, cap):
        return None
    spelt = _spellings(len(cells), spelling)
    starts = sorted(spelt)
    best = None
    height = 4
    while True:
        plan = _plan(cells, height, spelt, starts, prefix)
        if plan is not None:
            area = max(height, tall) * (2 * len(plan[0]) + 1 + wide)
            if best is None or area < best[0]:
                best = area, height, plan
        # Thirty rows past the best, or past any climb.
        if (best is not None and height > best[1] + 30) or height > 3 * len(cells) + 10:
            break
        height += 1
    if best is None:
        return None
    pairs, floor = best[2]
    grid = _draw(cells, pairs, floor, spelt)
    # The first memory stem's vine leaves its ``\`` going ``\``: a steered
    # character left of it on row 2 (the last feeder's) would take it in.
    shift = 2 * len(pairs) - 2 + (grid.get((2, 2 * len(pairs)), " ") in "oO@*\\^")
    for (row, col), ch in block.items():
        assert (row, col + shift) not in grid
        grid[row, col + shift] = ch
    return grid, [x + shift for x in inputs]
