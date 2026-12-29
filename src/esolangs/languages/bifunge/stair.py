"""The comb's lookup with its mux on a staircase of dead-end stubs.

The header, comb and leaves are :func:`.comb.lookup`'s.  The mux runs along one
row, turning down a row at either edge.  At a fork the path steps down a row:
``DOWN`` at (y, x), then a ``HORIZONTAL`` at (y + 1, x), and it goes on along
row y + 1.  The arm that drops runs into a straight stub behind the fork on that
row, which ends in a ``HORIZONTAL``: it pops a bit the stub pushed and sends the
pointer back over the same cells, and at the fork a second known bit sends it on.
There is no skip arm.  Heading east the stub lies west, taken on a 1, and is
``AND`` x c/2, ``ZERO``: run out and back, it folds the c dropped bits and a 0
into one 0, which the fork pops.  Heading west it lies east, taken on a 0, and is
``OR`` x c/2, ``ONE``, folding them and a 1 into one 1.  A stub taken on a 1
complements its stage's index bit in the chunk.  A fork with no room behind it
moves on a ``NOP`` cell at a time.  No stub pops below the bits it drops.

The page's lines this rests on, verbatim: "Pop a bit, if it's 1, change IP
direction to left, otherwise right." (0110), "Pop two bits, AND them, and push
the result." (0001), "Pop two bits, OR them, and push the result." (0010),
"Push a 0 bit onto stack." (1110), "Push a 1 bit onto stack." (1111).
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.comb import _AHEAD, _Cells, _put, lookup


def stair_lookup(
    table: str,
    front_reads: bytes,
    stages: Sequence[bytes],
    tail: bytes,
    m: int,
    *,
    west: bool,
) -> _Cells:
    """Return the lookup with ``m`` mux inputs on a staircase, ``m >= 2``."""

    def mux(cells: _Cells, width: int, f: int, y: int, facing: int) -> int:
        return _stair(cells, stages, tail, width, f, y, west=west, facing=facing)

    return lookup(table, front_reads, m, mux)


def _stub(count: int, dx: int) -> tuple[int, ...]:
    """Return a stub's cells from the fork outward, for a row heading ``dx``."""
    if dx > 0:
        body = (Command.AND,) * (count // 2) + (Command.ZERO,)
    else:
        body = (Command.OR,) * (count // 2) + (Command.ONE,)
    return (*body, Command.HORIZONTAL)


def _stair(
    cells: _Cells,
    stages: Sequence[bytes],
    tail: bytes,
    width: int,
    f: int,
    y: int,
    *,
    west: bool,
    facing: int,
) -> int:
    """Lay the mux from the bus at ``(y, f + 1)``; return the flipped index bits.

    ``facing`` is -1 when the grid is mirrored after, so a stub takes the side
    it will face then.  The last stage needs no fork (:mod:`.comb`).
    """
    m = len(stages)
    flow: list[int | tuple[int, int]] = []
    for stage, seq in enumerate(stages):
        flow += seq
        if stage == m - 1:
            flow += (Command.AND, Command.XOR)
        else:
            flow.append((stage, 1 << (m - 1 - stage)))
    flow += tail
    _put(cells, y, f + 1, Command.LEFT if west else Command.RIGHT)
    dx = -1 if west else 1
    x = f + 1 + dx
    flips = 0
    i = waits = 0
    while i < len(flow):
        if x == (width - 1 if dx > 0 else 0):
            _put(cells, y, x, Command.DOWN)
            _put(cells, y + 1, x, _AHEAD[-dx])
            y, dx = y + 1, -dx
            x += dx
            continue
        part = flow[i]
        if isinstance(part, int):
            _put(cells, y, x, part)
            x += dx
            i += 1
            continue
        stage, count = part
        real = dx * facing
        stub = _stub(count, real)
        far = x - dx * len(stub)
        room = (
            0 <= far <= width - 1
            and (y + 1, x) not in cells
            and all((y + 1, x - dx * j) not in cells for j in range(1, len(stub) + 1))
        )
        if not room:
            # The rows below are blank: a fork waits out at most a row and a stub.
            waits += 1
            assert waits <= 2 * width, "a fork found no room"
            _put(cells, y, x, Command.NOP)
            x += dx
            continue
        _put(cells, y, x, Command.DOWN)
        _put(cells, y + 1, x, Command.HORIZONTAL)
        for j, command in enumerate(stub, 1):
            _put(cells, y + 1, x - dx * j, command)
        if real > 0:
            flips |= 1 << (m - 1 - stage)
        y += 1
        x += dx
        i += 1
        waits = 0
    return flips
