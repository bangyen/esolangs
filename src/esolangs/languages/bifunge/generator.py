"""Bifunge Boolean generator: lookups of chunks, or a walk over few states.

XOR-fold each essential ASCII digit and AND-fold each ignored digit to zero.
OR discards that zero without changing the previous bit. A leading ignored
digit leaves its explicit zero below the routing bits.

The lookup (:func:`_lookup`) routes the pointer by the first half of the
essential inputs, last to first, through two interleaved combs. Each leaf pushes
the table bits its row leaves open, and one shared mux picks among them by the
other inputs, read as they are needed. One comb whose leaves run out and back
(:mod:`.comb`) races it at three mux widths, its mux on a staircase of dead-end
stubs (:mod:`.stair`), where the first input's read prints the output's seven
high bits. The walk (:mod:`.walk`) loops
over the inputs for a table few states answer. The smallest grid ships.
A constant table is one row: the reads, its digit and the tail.

Size:
    O(T) characters, n=4 parity: 515 chars (walk),
    n=10 random 1847: 6,271 chars, n=12 random 1847: 19,705 chars.
"""

from collections.abc import Iterator, Sequence

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.stair import stair_lookup
from esolangs.languages.bifunge.walk import rows, walk
from esolangs.runtime._program import Program

_BYTE = (Command.INPUT,) * 8
_READ = _BYTE + (Command.XOR,) * 7
_DISCARD = _BYTE + (Command.AND,) * 7 + (Command.OR,)
#: No previous bit exists: keep the explicit zero.
_FIRST_DISCARD = (*_DISCARD[:-1], Command.NOP)
_DIGITS = (Command.ZERO, Command.ONE)
_TAIL = (
    (
        Command.ZERO,
        Command.ZERO,
        Command.ZERO,
        Command.ONE,
        Command.ONE,
        Command.ZERO,
        Command.ZERO,
    )
    + (Command.OUTPUT,) * 8
    + (Command.HALT,)
)
# A NOP is drawn blank: a space is even, the same zero bit as "0", and
# trailing ones drop because unwritten cells are NOPs.
_TOP = ("  ", *(f"{opcode >> 2:02b}" for opcode in range(1, 16)))
_BOTTOM = ("  ", *(f"{opcode & 3:02b}" for opcode in range(1, 16)))


def _render(grid: list[bytearray]) -> str:
    return "\n".join(
        "".join(pairs[opcode] for opcode in row).rstrip(" ")
        for row in grid
        for pairs in (_TOP, _BOTTOM)
    )


_DROP = (Command.ZERO, Command.AND, Command.OR)
#: The last column a small table's rows run to: a reader of 15 folds in two.
_LANE = 12
type _Cells = dict[tuple[int, int], int]


def bifunge(truth_table: str) -> str:
    """Emit a playfield: the lookup, or the walk where that is smaller."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        reads = _FIRST_DISCARD + _DISCARD * (n - 1)
        return _render([bytearray((*reads, _DIGITS[int(bit)], *_TAIL))])
    best = _render(rows(_lookup(truth_table)))
    for cells in _stair_lookups(truth_table):
        best = min(best, _render(rows(cells)), key=grid_rank)
    if (found := machine(truth_table)) is not None:
        best = min(best, _render(walk(found, n, _READ, _TAIL)), key=grid_rank)
    return best


def _reads(weights: Sequence[int], front: int) -> tuple[bytes, list[bytes], bytes]:
    """Return the reads before the combs, each later input's stage and the tail.

    Each later input is read on its stage before its branch; ignored ones between
    are discarded there, trailing ones before the tail.
    """
    reads = [bytes(_READ if weight else _DISCARD) for weight in weights]
    if not weights[0]:
        reads[0] = bytes(_FIRST_DISCARD)
    live = [at for at, weight in enumerate(weights) if weight]
    split = live[front - 1] + 1
    stages: list[bytes] = []
    pending = b""
    for at in range(split, len(reads)):
        pending += reads[at]
        if weights[at]:
            stages.append(pending)
            pending = b""
    return b"".join(reads[:split]), stages, pending + bytes(_TAIL)


def _lookup(truth_table: str) -> _Cells:
    """Push the chunk the first inputs pick; the rest select its bit."""
    weights, table = input_weights(truth_table, _validate_truth_table(truth_table))
    live = sum(1 for weight in weights if weight)
    cells: _Cells = {}
    m = live // 2
    front = live - m
    head, stages, tail = _reads(weights, front)
    lane = max(2 * front + 1 + (1 << m), _LANE)
    base = _west(cells, head, 0, 1, lane) + 2
    # The snake heads west along its last row: turn into the combs' first split.
    cells[base - 2, 1] = Command.DOWN
    _chunk_comb(cells, table, m, front, base, lane)
    _chunk_mux(cells, stages, tail, base + (1 << front), lane)
    return cells


def _comb_widths(live: int) -> range:
    """Return the mux widths raced: ``live // 2`` and the two above, below ``live``.

    Every width from 1 won only these with the ribbon mux it replaced, on random
    and benchmark tables at n=4..13 (2026-12-26).
    """
    return range(max(1, live // 2), min(live, live // 2 + 3))


#: Switched off by the plain audit.
_stair_lookup = stair_lookup


def _stair_lookups(truth_table: str) -> Iterator[_Cells]:
    """Yield the staircase lookups (:mod:`.stair`) at each width from 2, both ways.

    The first input's read prints the output's high bits.
    """
    weights, table = input_weights(truth_table, _validate_truth_table(truth_table))
    live = sum(1 for weight in weights if weight)
    for m in _comb_widths(live):
        if m < 2:
            continue
        head, stages, tail = _reads(weights, live - m)
        if (printing := _prefixed(weights, head, tail)) is not None:
            head, tail = printing
        for west in (False, True):
            cells = _stair_lookup(table, head, stages, tail, m, west=west)
            if cells is not None:
                yield cells


#: The first input's byte read with its seven high bits printed on the way: they
#: are those of the output, "0" and "1" alike, and its low bit is the input.
_PRINTING_READ = bytes((Command.INPUT, Command.OUTPUT) * 7 + (Command.INPUT,))


def _prefixed(
    weights: Sequence[int], head: bytes, tail: bytes
) -> tuple[bytes, bytes] | None:
    """Return the reads and tail with the first read printing.

    The tail then outputs only the answer bit.  Both buffers are a "big-endian
    byte", so the seven bits print in the order they are read.  An ignored first
    input's low bit takes the place of its explicit zero, at the bottom of the
    stack, which nothing pops.
    """
    first = len(_READ) if weights[0] else len(_FIRST_DISCARD)
    return _PRINTING_READ + head[first:], tail[: -len(_TAIL)] + bytes(
        (Command.OUTPUT, Command.HALT)
    )


def _chunk_comb(
    cells: _Cells, table: str, m: int, front: int, base: int, lane: int
) -> None:
    """Draw a comb from either edge, each one's leaves on the other's node rows.

    Row ``base - 1`` sends a 1 west and a 0 east.  In a comb, slot i's leaf is
    on every second row and a node on the row between its halves; depth d's
    entry is d columns in and its ``VERTICAL`` one further: the stack top sends
    1 up and 0 down.  A leaf pushes its chunk in index order, so the top half
    answers a first mux input of 1, and turns down just short of the other
    comb.  Each comb's bus crosses the other's leaves on a ``NOP``.
    """
    levels = front - 1

    def build(side: int, depth: int, a: int, b: int, prefix: int) -> None:
        def put(y: int, x: int, command: int) -> None:
            cells[y, lane - x if side else x] = command

        entry = Command.LEFT if side else Command.RIGHT
        if b - a == 1:
            y = base + 2 * a + side
            put(y, levels, entry)
            chunk = table[prefix << m : (prefix + 1) << m]
            for x, bit in enumerate(chunk, levels + 2):
                put(y, x, _DIGITS[int(bit)])
            put(y, lane - levels - 1, Command.DOWN)
            return
        mid = (a + b) // 2
        y = base + 2 * mid - 1 + side
        put(y, depth, entry)
        put(y, depth + 1, Command.VERTICAL)
        build(side, depth + 1, a, mid, prefix | (2 << depth))
        build(side, depth + 1, mid, b, prefix)

    cells[base - 1, 0] = cells[base - 1, lane] = Command.DOWN
    cells[base - 1, 1] = Command.HORIZONTAL
    for side in (0, 1):
        build(side, 0, 0, 1 << levels, 1 - side)
        # Both buses turn west on the row above the mux.
        bus = lane - levels - 1 if side == 0 else levels + 1
        cells[base + (1 << front), bus] = Command.LEFT


def _drops(count: int) -> bytes:
    """Return what drops ``count`` bits: OR them into one, AND it to 0, OR it away."""
    return bytes((Command.OR,) * (count - 1) + _DROP)


def _chunk_mux(
    cells: _Cells, stages: list[bytes], tail: bytes, y: int, lane: int
) -> None:
    """Select one chunk bit and print it, in lines that turn at the edges.

    The buses turn west on row ``y`` into lane 0.  A stage reads an input, then a
    ``VERTICAL`` sends a 1 along the blank row above and a 0 along the row below,
    which drops the top half; the two meet again on the line.  Bits below the
    selected half are never read again, so the drops leave them.
    """
    flow: list[bytes] = []
    for at, seq in enumerate(stages, 1):
        flow += [*(bytes((command,)) for command in seq), _drops(1 << len(stages) - at)]
    flow += [bytes((command,)) for command in tail]
    # A lone command takes a cell, a run of drops two more for its ends.
    lines: list[list[bytes]] = [[]]
    room = lane - 1
    for part in flow:
        width = len(part) if len(part) == 1 else len(part) + 2
        if width > room:
            lines.append([])
            room = lane - 1
        lines[-1].append(part)
        room -= width
    cells[y, 0] = Command.DOWN
    x, dx, above = 0, 1, 0
    for at, line in enumerate(lines):
        forks = max(map(len, line)) > 1
        y += 1 + above + forks
        ahead = Command.RIGHT if dx > 0 else Command.LEFT
        cells[y, x] = ahead
        for part in line:
            x += dx
            if len(part) == 1:
                cells[y, x] = part[0]
                continue
            cells[y, x] = Command.VERTICAL
            cells[y - 1, x] = cells[y + 1, x] = ahead
            cells.update(((y + 1, x + dx * i), c) for i, c in enumerate(part, 1))
            x += dx * (len(part) + 1)
            cells[y - 1, x], cells[y, x], cells[y + 1, x] = (
                Command.DOWN,
                ahead,
                Command.UP,
            )
        if at < len(lines) - 1:
            x = lane if dx > 0 else 0
            cells[y, x] = Command.DOWN
        dx, above = -dx, forks


def _west(cells: _Cells, seq: bytes, y: int, x: int, lane: int) -> int:
    """Lay ``seq`` as :func:`_snake` does; return the row it ends on heading west."""
    y, x, dx = _snake(cells, seq, y, x, lane)
    if dx > 0:
        cells[y, x] = Command.DOWN
        y += 1
        cells[y, x] = Command.LEFT
    return y


def _snake(
    cells: _Cells, seq: bytes, y: int, x: int, lane: int
) -> tuple[int, int, int]:
    """Lay ``seq`` east from (y, x); return the next free cell and its heading.

    It fills columns 1..lane-1, turning down a row at either edge.
    """
    dx = 1

    def step() -> None:
        nonlocal y, x, dx
        if x == (lane - 1 if dx > 0 else 1):
            cells[y, x] = Command.DOWN
            y, dx = y + 1, -dx
            cells[y, x] = Command.RIGHT if dx > 0 else Command.LEFT
            x += dx

    for command in seq:
        step()
        cells[y, x] = command
        x += dx
    step()
    return y, x, dx


def bifunge_request(request: GenerationRequest) -> Program:
    """Emit source through the registered Boolean backend."""
    return bifunge(request.table)
