"""Bifunge Boolean generator: a lookup of chunks, or a walk over few states.

XOR-fold each essential ASCII digit and AND-fold each ignored digit to zero.
OR discards that zero without changing the previous bit. A leading ignored
digit leaves its explicit zero below the routing bits.

The lookup (:func:`_lookup`) routes the pointer by the first half of the
essential inputs, last to first, through two interleaved combs. Each leaf pushes
the table bits its row leaves open, and one shared mux picks among them by the
other inputs, read as they are needed. The walk (:mod:`.walk`) loops over the
inputs for a table few states answer. The smaller grid ships.
A constant table is one row: the reads, its digit and the tail.

Size:
    O(T) characters, n=4 parity: 515 chars (walk),
    n=10 random 1847: 7,687 chars, n=12 random 1847: 22,857 chars.
"""

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import input_weights
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.bifunge._commands import Command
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
    if (found := machine(truth_table)) is not None:
        best = min(best, _render(walk(found, n, _READ, _TAIL)), key=grid_rank)
    return best


def _lookup(truth_table: str) -> _Cells:
    """Push the chunk the first inputs pick; the rest select its bit."""
    weights, table = input_weights(truth_table, _validate_truth_table(truth_table))
    reads = [bytes(_READ if weight else _DISCARD) for weight in weights]
    if not weights[0]:
        reads[0] = bytes(_FIRST_DISCARD)
    live = [at for at, weight in enumerate(weights) if weight]
    cells: _Cells = {}
    m = len(live) // 2
    front = len(live) - m
    split = live[front - 1] + 1
    # Each later input is read on its stage row before its branch; ignored
    # ones between are discarded there, trailing ones before the tail.
    stages: list[bytes] = []
    pending = b""
    for at in range(split, len(reads)):
        pending += reads[at]
        if weights[at]:
            stages.append(pending)
            pending = b""
    # The drop snake needs a column past the branch to turn in.
    lane = max(2 * front + 1 + (1 << m), _LANE, *(len(seq) + 3 for seq in stages))
    base = _west(cells, b"".join(reads[:split]), 0, 1, lane) + 2
    # The snake heads west along its last row: turn into the combs' first split.
    cells[base - 2, 1] = Command.DOWN
    _chunk_comb(cells, table, m, front, base, lane)
    end = _chunk_mux(cells, stages, base + (1 << front), m, lane) + 1
    cells[end, 0] = Command.RIGHT
    _snake(cells, pending + bytes(_TAIL), end, 1, lane)
    return cells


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
        # Both buses turn west on the mux's first row.
        bus = lane - levels - 1 if side == 0 else levels + 1
        cells[base + (1 << front), bus] = Command.LEFT


def _chunk_mux(cells: _Cells, stages: list[bytes], y: int, m: int, lane: int) -> int:
    """Select one chunk bit; return the row whose lane-0 cell turns down last.

    The buses turn west on row ``y`` into lane 0.  Each stage's read runs east
    from column 1 on the next row and drops into a ``HORIZONTAL``: a 1 goes
    straight back to lane 0, a 0 east into a snake of drops that ends there.
    Bits below the selected half are never read again, so the drops leave them.
    """
    cells[y, 0] = Command.DOWN
    for at, seq in enumerate(stages, 1):
        y += 1
        cells[y, 0] = Command.RIGHT
        cells.update(((y, x), c) for x, c in enumerate(seq, 1))
        branch = len(seq) + 1
        cells[y, branch] = Command.DOWN
        y += 1
        cells[y, branch] = Command.HORIZONTAL
        cells[y, 0] = Command.DOWN
        y = _west(cells, bytes(_DROP) * (1 << (m - at)), y, branch + 1, lane)
        cells[y, 0] = Command.DOWN
    return y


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
