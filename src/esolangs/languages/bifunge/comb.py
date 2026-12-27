"""One comb whose leaves run out and back, and a mux on a two-row ribbon.

The front inputs are read first, along snake rows and then down column 0, whose
cells above the root the pointer passes anyway.  A comb on the left routes the
pointer by them, last to first; a node over leaves ``[a, b)`` stands on the west
row of leaf ``mid - 1``, its entry in column ``depth`` and its ``VERTICAL`` one
further, a 1 going up.  Leaf ``i`` pushes half its chunk east along row
``2i`` and the rest back west along row ``2i + 1``, then turns down the bus in
column ``f + 1``, which crosses the east rows on a ``NOP``.

The mux stands on main rows two apart, turning at the edges.  A stage reads its
input and forks: the arm that drops the top half runs on one neighbouring row and
comes back, the other hops two cells over the other row.  A drop may go on either
side, the row above first: a drop that goes up is taken on a 1, so that stage's
index bit is complemented in the chunk.  A drop may run on past a turn: it turns
down a column inside the edge, crossing the next main row on a blank of the same
fork.  The last stage needs no fork: its pair is pushed as ``a`` and ``a ^ b``, and
``AND``, ``XOR`` leave ``a ^ (bit & (a ^ b))``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence

from esolangs.languages.bifunge._commands import Command

type _Cells = dict[tuple[int, int], int]
type _Position = tuple[bool, int, int, int]
type _At = Callable[[int], _Position]

_DIGITS = (Command.ZERO, Command.ONE)
_AHEAD = {1: Command.RIGHT, -1: Command.LEFT}
#: The narrowest playfield: a turn that a drop runs past needs room.
_NARROWEST = 8


def comb_lookup(
    table: str,
    front_reads: bytes,
    stages: Sequence[bytes],
    tail: bytes,
    m: int,
    *,
    west: bool,
    above_first: bool,
) -> _Cells:
    """Return the cells of the lookup with ``m`` mux inputs, ``len(stages) == m``."""
    f = (len(table).bit_length() - 1) - m
    half = 1 << (m - 1)
    width = max(f + 3 + half, _NARROWEST)
    cells: _Cells = {}
    base, rest, mirrored = _header(cells, front_reads, width, f)
    for k, command in enumerate(rest):
        _put(cells, base + k, 0, command)
    leaves: list[int] = []
    _comb(cells, leaves, base, 0, 0, 1 << f, 0)
    for i in range(1 << f):
        y = base + 2 * i
        _put(cells, y, f, Command.RIGHT)
        _put(cells, y, f + 2 + half, Command.DOWN)
        _put(cells, y + 1, f + 2 + half, Command.LEFT)
        _put(cells, y + 1, f + 1, Command.DOWN)
        for j in range(half):
            # Placeholders: the mux's sides fix the order.
            _put(cells, y, f + 2 + j, Command.ZERO)
            _put(cells, y + 1, f + 1 + half - j, Command.ZERO)
    flips = _ribbon(
        cells,
        stages,
        tail,
        width,
        f,
        base + (2 << f),
        west=west,
        above_first=above_first,
    )
    for i, prefix in enumerate(leaves):
        chunk = table[prefix << m : (prefix + 1) << m]
        order = []
        for k in range(1 << m):
            index = k ^ flips
            bit = int(chunk[index])
            if index & 1:
                bit ^= int(chunk[index ^ 1])
            order.append(_DIGITS[bit])
        y = base + 2 * i
        for j in range(half):
            cells[y, f + 2 + j] = order[j]
            cells[y + 1, f + 1 + half - j] = order[half + j]
    if mirrored:
        swap: dict[int, int] = {
            Command.LEFT: Command.RIGHT,
            Command.RIGHT: Command.LEFT,
        }
        cells = {(y, width - 1 - x): swap.get(c, c) for (y, x), c in cells.items()}
    return cells


def _put(cells: _Cells, y: int, x: int, command: int) -> None:
    assert cells.get((y, x), command) == command, (y, x)
    cells[y, x] = command


def _header(cells: _Cells, reads: bytes, width: int, f: int) -> tuple[int, bytes, bool]:
    """Lay ``reads`` on the fewest snake rows, the rest down column 0.

    Return the rows, what goes down column 0 and whether the grid is to be
    mirrored: an odd count starts west at the edge.
    """
    taken = max(0, len(reads) - ((1 << f) - 1))
    rows = 1
    while _room(rows, width) < taken:
        rows += 1
    slots, turns = _slots(rows, width)
    for (y, x), command in zip(slots, reads[:taken], strict=False):
        _put(cells, y, x, command)
    for (y, x), command in turns.items():
        _put(cells, y, x, command)
    return rows, reads[taken:], rows % 2 == 1


def _room(rows: int, width: int) -> int:
    """Return the command cells of ``rows`` snake rows (:func:`_slots`)."""
    if rows == 1:
        return width - 1
    # The first row takes width - 1 from column 0 or width - 2 from the east edge,
    # the last width - 2, the others width - 3 between their turns.
    first = width - 1 if rows % 2 == 0 else width - 2
    return first + width - 2 + (rows - 2) * (width - 3)


def _slots(
    rows: int, width: int
) -> tuple[list[tuple[int, int]], dict[tuple[int, int], int]]:
    """Return the command cells and turns of ``rows`` snake rows ending down column 0.

    An even count starts at (0, 0) heading east; an odd one at the east edge
    heading west, drawn mirrored after.
    """
    slots: list[tuple[int, int]] = []
    turns: dict[tuple[int, int], int] = {}
    dx = 1 if rows % 2 == 0 else -1
    for y in range(rows):
        last = y == rows - 1
        if dx > 0:
            if y:
                turns[y, 1] = Command.RIGHT
            slots += [(y, x) for x in range(0 if y == 0 else 2, width - 1)]
            turns[y, width - 1] = Command.DOWN
        else:
            if y:
                turns[y, width - 1] = Command.LEFT
            start = width - 1 if y == 0 else width - 2
            slots += [(y, x) for x in range(start, 0 if last else 1, -1)]
            turns[y, 0 if last else 1] = Command.DOWN
        dx = -dx
    return slots, turns


def _comb(
    cells: _Cells, leaves: list[int], base: int, depth: int, a: int, b: int, prefix: int
) -> None:
    """Draw the nodes over leaves ``[a, b)``; ``leaves[i]`` is leaf ``i``'s chunk."""
    if b - a == 1:
        leaves.append(prefix)
        return
    mid = (a + b) // 2
    y = base + 2 * mid - 1
    _put(cells, y, depth, Command.RIGHT)
    _put(cells, y, depth + 1, Command.VERTICAL)
    _comb(cells, leaves, base, depth + 1, a, mid, prefix | 1 << depth)
    _comb(cells, leaves, base, depth + 1, mid, b, prefix)


def _positions(y: int, x: int, width: int, dx: int) -> Iterator[_Position]:
    """Yield the ribbon's main cells as (is a cell, row, column, heading)."""
    while True:
        edge = width - 1 if dx > 0 else 0
        while x != edge:
            yield True, y, x, dx
            x += dx
        yield False, y, x, dx
        y, dx = y + 2, -dx
        x = edge + dx


def _drops(count: int) -> bytes:
    """Return what drops ``count`` bits: OR them into one, AND it to 0, OR it away."""
    return bytes((Command.OR,) * (count - 1) + (Command.ZERO, Command.AND, Command.OR))


def _ribbon(
    cells: _Cells,
    stages: Sequence[bytes],
    tail: bytes,
    width: int,
    f: int,
    y: int,
    *,
    west: bool,
    above_first: bool,
) -> int:
    """Lay the mux from the bus at ``(y, f + 1)``; return the flipped index bits."""
    m = len(stages)
    flow: list[int | tuple[int, bytes]] = []
    for stage, seq in enumerate(stages):
        flow += seq
        if stage == m - 1:
            flow += (Command.AND, Command.XOR)
        else:
            flow.append((stage, _drops(1 << (m - 1 - stage))))
    flow += tail
    _put(cells, y, f + 1, Command.LEFT if west else Command.RIGHT)
    walk = _positions(y, f if west else f + 2, width, -1 if west else 1)
    seen: list[_Position] = []

    def at(k: int) -> _Position:
        while len(seen) <= k:
            seen.append(next(walk))
        return seen[k]

    turned: set[int] = set()

    def turn(k: int) -> None:
        if k not in turned:
            _, ty, tx, tdx = at(k)
            _put(cells, ty, tx, Command.DOWN)
            cells.setdefault((ty + 1, tx), Command.NOP)
            _put(cells, ty + 2, tx, _AHEAD[-tdx])
            turned.add(k)

    flips = 0
    sides = (-1, 1) if above_first else (1, -1)
    k = 0
    # A fork fits within two lines of padding: the row above a line with none is free.
    budget = (
        len(flow)
        + 4 * width * (m + 1)
        + sum(len(p[1]) for p in flow if isinstance(p, tuple))
    )
    for part in flow:
        while not at(k)[0]:
            turn(k)
            k += 1
        if isinstance(part, int):
            _, py, px, _ = at(k)
            _put(cells, py, px, part)
            k += 1
            continue
        stage, run = part
        while (plan := _fork(at, k, run, cells, sides)) is None:
            assert k < budget, "a fork found no room"
            if at(k)[0]:
                cells.setdefault(at(k)[1:3], Command.NOP)
            else:
                turn(k)
            k += 1
        side, writes, end = plan
        for (wy, wx), command in writes.items():
            if command == Command.NOP:
                cells.setdefault((wy, wx), Command.NOP)
            else:
                _put(cells, wy, wx, command)
        for j in range(k, end + 1):
            if not at(j)[0]:
                turn(j)
        if side < 0:
            flips |= 1 << (m - 1 - stage)
        k = end + 1
    return flips


def _fork(
    at: _At, s: int, run: bytes, cells: _Cells, sides: tuple[int, int]
) -> tuple[int, _Cells, int] | None:
    """Plan a fork whose ``VERTICAL`` is main cell ``s``: side, cells, join."""
    first, after = at(s), at(s + 1)
    if not (first[0] and after[0] and after[1] == first[1]):
        return None
    for side in sides:
        plan = _plan(at, s, run, side)
        if plan is not None and not any(key in cells for key in plan[0]):
            return side, plan[0], plan[1]
    return None


def _plan(at: _At, s: int, run: bytes, side: int) -> tuple[_Cells, int] | None:
    """Return a fork's cells and join index with its drops on ``side``, or None."""
    _, y, x, dx = at(s)
    x1 = at(s + 1)[2]
    writes: _Cells = {}

    def claim(key: tuple[int, int], command: int) -> bool:
        if writes.get(key, command) != command:
            return False
        writes[key] = command
        return True

    hop = Command.DOWN if side > 0 else Command.UP
    if not all(
        (
            claim((y, x), Command.VERTICAL),
            claim((y - side, x), _AHEAD[dx]),
            claim((y - side, x1), hop),
            claim((y, x1), _AHEAD[dx]),
            claim((y + side, x), _AHEAD[dx]),
        )
    ):
        return None
    crossings = []
    placed = 0
    previous = at(s + 1)
    k = s + 1
    while True:
        here = at(k)
        if not here[0]:
            # The drop turns down a column inside the edge and on along the far row.
            _, py, px, pdx = previous
            if (py + side, px) == (y + side, x):
                return None
            placed -= 1
            writes[py + side, px] = Command.DOWN
            crossings.append((py + 1 + side, px))
            k += 1
            previous = at(k)
            _, ny, nx, _ = previous
            if not claim((ny + side, nx), _AHEAD[-pdx]):
                return None
            k += 1
            continue
        _, hy, hx, hdx = here
        if placed == len(run):
            if previous[1] != hy:
                return None
            if not (
                claim((hy + side, hx), Command.UP if side > 0 else Command.DOWN)
                and claim((hy, hx), _AHEAD[hdx])
            ):
                return None
            break
        if not claim((hy + side, hx), run[placed]):
            return None
        placed += 1
        previous = here
        k += 1
    for j in range(s + 2, k):
        if at(j)[0]:
            writes.setdefault(at(j)[1:3], Command.NOP)
    if any(writes.get(c) != Command.NOP for c in crossings):
        return None
    return writes, k
