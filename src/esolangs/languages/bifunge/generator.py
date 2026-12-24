"""Bifunge Boolean generator racing trees, a reduced diagram, a lattice and a walk.

XOR-fold each essential ASCII digit and AND-fold each ignored digit to zero.
OR discards that zero without changing the previous bit. A leading ignored
digit leaves its explicit zero below the routing bits. The stack routes
the IP from the last input to the first. Each tree leaf uses the held
first bit to select an answer and writes one byte. Five layouts compete
on grid area, every NOP drawn blank:

- An alternating horizontal and vertical tree.  Midpoint splits leave each
  subtree in its own rectangle. A leaf preserves, inverts or overwrites
  the held bit before writing the answer; a shared-tail tree also races
  leaves over the last two inputs (:func:`_quad_ops`), one level shallower.
  The tree area is O(T), including the reader's O(n√T) cells.
- The reduced decision diagram (:func:`_bifunge_diagram`), one node per
  distinct subtable at each level, so repeated subtables share one wire.
  Its reader folds and its answers share one tail, as the lattice's do.
  Its area is sized before it is built, since a wide diagram outgrows O(T).
- A lattice of (u+1)(u+2)/2 nodes routed by set-input count, for a table
  symmetric on its u essential inputs (:func:`_bifunge_counted`): 2u+1
  rows, the reader folded into full-height columns and one shared tail
  (n=10 majority 2,288 to 462 commands).
- From n=8, two interleaved combs over the first u-m essential inputs whose
  leaves push 2^m table bits, and one shared mux over the rest
  (:func:`_bifunge_chunks`); random tables ship it.
- A loop over the inputs for a table few states answer (:mod:`.walk`), whose
  area grows with the states, not the inputs: n=12 two adjacent ones 2,772 to
  836 characters.

Where the leading inputs leave two tables, two shared-tail trees stack
(:func:`_bifunge_halves`).
A rest that splits again takes another.

Size:
    O(T) characters, n=4 parity: 487 chars (walk),
    n=10 random 1847: 7,695 chars, n=12 random 1847: 22,865 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.grid import grid_rank
from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    input_weights,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.bifunge._commands import Command
from esolangs.languages.bifunge.walk import walk
from esolangs.runtime._program import Program

_BYTE = (Command.INPUT,) * 8
_READ = _BYTE + (Command.XOR,) * 7
_DISCARD = _BYTE + (Command.AND,) * 7 + (Command.OR,)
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
_LEAF_LENGTH = 1 + len(_TAIL)
_PAIR_RESULT = {
    "00": Command.ZERO,
    "01": Command.NOP,
    "10": Command.NOT,
    "11": Command.ONE,
}
_PAIR_BAND = _LEAF_LENGTH + 2
_SHARED_BAND = 4
#: Below eight inputs the chunk route never wins on area (n=7 random: 2,496
#: cells against the shared tree's 2,176).
_CHUNK_MIN = 8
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


def _columns(ops: bytes, height: int, *, down: bool, count: int) -> list[bytearray]:
    """Fold ``ops`` into ``count`` full-height columns, entered from the left.

    The first column runs down from row 0 if ``down``, else up from the
    bottom row; each turns right at its far end and the next runs back.
    The final column holds what is left and does not turn.
    """
    room = height - 2
    columns = []
    at = 0
    for index in range(count):
        column = bytearray(height)
        take = len(ops) - at if index == count - 1 else room
        rows = range(1, height) if down else range(height - 2, -1, -1)
        column[0 if down else height - 1] = Command.DOWN if down else Command.UP
        for row, op in zip(rows, ops[at : at + take], strict=False):
            column[row] = op
        if index < count - 1:
            column[height - 1 if down else 0] = Command.RIGHT
        at += take
        columns.append(column)
        down = not down
    return columns


def _reader_columns(reader: bytes, height: int, row: int) -> list[bytearray]:
    """Fold ``reader`` into the fewest columns whose last leaves along ``row``."""
    room, count = height - 2, 1
    # Odd columns run down and reach ``row`` from above, even ones from below.
    while (count - 1) * room + (row - 1 if count % 2 else room - row) < len(reader):
        count += 1
    columns = _columns(reader, height, down=True, count=count)
    columns[-1][row] = Command.RIGHT
    return columns


def _answer_columns(answers: dict[int, int], height: int) -> list[bytearray]:
    """Print the digit pushed on each row of ``answers`` through one tail.

    A leaf's pointer falls down one shared channel to the tail beside it.
    """
    leaves, channel = bytearray(height), bytearray(height)
    for row, bit in answers.items():
        leaves[row] = _DIGITS[bit]
        channel[row] = Command.DOWN
    channel[height - 1] = Command.RIGHT
    # The last tail column has no turn, so it holds one command more.
    count = -(-(len(_TAIL) - 1) // (height - 2))
    return [leaves, channel, *_columns(bytes(_TAIL), height, down=False, count=count)]


def _render_columns(columns: list[bytearray]) -> str:
    return _render([bytearray(row) for row in zip(*columns, strict=True)])


def _bifunge_counted(outputs: str, reader: bytes) -> str:
    """Route by the set-input count through a lattice, one node per count.

    ``outputs`` is the table by count over its u essential inputs, whose
    bits ``reader`` pushes.  The grid is 2u+1 rows.  The reader folds into
    full-height columns and leaves its last one on row u, heading right.
    Node (d, k), with d bits popped and k of them set, sits at column d of
    the lattice, row u+d-2k: a popped 1 goes up to (d+1, k+1), a 0 down to
    (d+1, k).  Neighbouring nodes share the arrow between them, so paths
    with equal counts merge.  Leaf k pushes its answer on row 2u-2k, falls
    down one shared channel and prints through one tail folded up beside it.
    """
    u = len(outputs) - 1
    height = 2 * u + 1
    # The last reader column runs to row u, from whichever end it enters.
    columns = _reader_columns(reader, height, u)
    for depth in range(u):
        column = bytearray(height)
        for count in range(depth + 1):
            y = u + depth - 2 * count
            column[y] = Command.VERTICAL
            column[y - 1] = column[y + 1] = Command.RIGHT
        columns.append(column)
    columns += _answer_columns(
        {2 * (u - count): int(bit) for count, bit in enumerate(outputs)}, height
    )
    return _render_columns(columns)


def bifunge(truth_table: str) -> str:
    """Emit a playfield; race the trees, chunks, diagram, lattice and walk."""
    best = _bifunge_tree(truth_table)
    n = len(truth_table).bit_length() - 1
    # Shared bottom tail + snake reader beats per-leaf tails
    # ([ablations.shared_bottom_tail]); n=4 random 952 cells to 3,136.
    best = min(best, _bifunge_shared_tree(truth_table), key=grid_rank)
    best = min(best, _bifunge_shared_tree(truth_table, quad=True), key=grid_rank)
    for tables in split_chains(truth_table, n):
        best = min(best, _bifunge_halves(tables), key=grid_rank)
    if n >= _CHUNK_MIN:
        # Chunks pushed per leaf and one shared mux ([ablations.chunk_mux]);
        # the least area sits at m = u//2 on random tables at n=9..16.
        u = sum(map(bool, input_weights(truth_table, n).weights))
        for m in range(max(1, u // 2 - 1), u // 2 + 2):
            if (chunks := _bifunge_chunks(truth_table, m)) is not None:
                best = min(best, chunks, key=grid_rank)
    reader, table = _reader(truth_table)
    used = len(table).bit_length() - 1
    if used and (outputs := counted_outputs(table, used)) is not None:
        best = min(best, _bifunge_counted(outputs, bytes(reader)), key=grid_rank)
    if len(table) > 1:
        levels = _levels(table)
        # Rank it before building: a wide diagram's area outgrows O(T).
        # Each command is 2x2 text cells.
        if 4 * _diagram_cells(levels) < grid_rank(best)[0]:
            best = min(best, _bifunge_diagram(bytes(reader), levels), key=grid_rank)
        if (found := machine(truth_table)) is not None:
            best = min(best, _render(walk(found, n, _READ, _TAIL)), key=grid_rank)
    return best


def _reader(truth_table: str) -> tuple[bytearray, str]:
    """Return the input strip and the table over its essential inputs."""
    inputs = _validate_truth_table(truth_table)
    weights, table = input_weights(truth_table, inputs)
    reader = bytearray(
        command for weight in weights for command in (_READ if weight else _DISCARD)
    )
    if not weights[0]:
        # No previous bit exists. Keep the explicit zero and the reader
        # length, which fixes the locations and distances of the branches.
        reader[len(_DISCARD) - 1] = Command.NOP
    return reader, table


type _Level = dict[int, tuple[int, int]]


def _levels(table: str) -> list[_Level]:
    """Return each level's distinct subtables and their (zero, one) children.

    The stack pops the last input first, so level d fixes the low d index
    bits: :func:`subtree_ids` of the bit-reversed table, in O(T).  The last
    level maps each leaf answer to itself.
    """
    n = len(table).bit_length() - 1
    flip = [0] * len(table)
    for index in range(1, len(table)):
        flip[index] = (flip[index >> 1] >> 1) | ((index & 1) << (n - 1))
    ids = subtree_ids("".join(table[index] for index in flip))
    levels: list[_Level] = []
    for depth in range(n):
        level: _Level = {}
        below = ids[depth + 1]
        for k, node in enumerate(ids[depth]):
            level.setdefault(node, (below[2 * k], below[2 * k + 1]))
        levels.append(level)
    levels.append({leaf: (leaf, leaf) for leaf in dict.fromkeys(ids[n])})
    return levels


def _diagram_cells(levels: list[_Level]) -> int:
    """Commands of the drawing between the reader and the tail."""
    return 3 * max(map(len, levels)) * sum(1 + len(level) for level in levels[1:])


def _bifunge_diagram(reader: bytes, levels: list[_Level]) -> str:
    """Route through the reduced diagram, one node per distinct subtable.

    Node i of a level sits on row 3i+1 of its column; a popped 1 leaves on
    row 3i, a 0 on row 3i+2.  Each child owns a channel column before the
    next level, where every edge into it turns toward row 3j+1 and then
    right.  Exit rows are never node rows, so a wire crosses other wires
    only on NOPs and merges only into its own child's channel.  The root
    takes the row that folds ``reader`` into the fewest columns.
    """
    height = 3 * max(map(len, levels))
    columns, root = min(
        ((_reader_columns(reader, height, row), row) for row in range(1, height, 3)),
        key=lambda fold: len(fold[0]),
    )
    rows = [root]
    for level, below in pairwise(levels):
        slot = {node: j for j, node in enumerate(below)}
        column = bytearray(height)
        channels = [bytearray(height) for _ in below]
        for row, (zero, one) in zip(rows, level.values(), strict=True):
            column[row] = Command.VERTICAL
            for exit_row, child in ((row + 1, zero), (row - 1, one)):
                target = 3 * slot[child] + 1
                column[exit_row] = Command.RIGHT
                channel = channels[slot[child]]
                channel[exit_row] = Command.DOWN if exit_row < target else Command.UP
                channel[target] = Command.RIGHT
        columns += [column, *channels]
        rows = [3 * j + 1 for j in range(len(below))]
    columns += _answer_columns(dict(zip(rows, levels[-1], strict=True)), height)
    return _render_columns(columns)


def _snake_reader(
    reader: bytearray, width: int, target_x: int, *, entered: bool = False
) -> list[bytearray]:
    """Snake ``reader`` across ``width``-wide rows, exiting down at ``target_x``.

    ``entered``: the pointer comes down column 0 instead of starting there.
    """
    rows: list[bytearray] = []
    idx = 0
    total = len(reader)
    row_index = 0
    while True:
        row = bytearray(width)
        rem = total - idx
        if row_index % 2 == 0:
            start = 0 if row_index == 0 and not entered else 1
            if start:
                row[0] = Command.RIGHT
            if rem <= target_x - start:
                row[start : start + rem] = reader[idx:]
                row[target_x] = Command.DOWN
                rows.append(row)
                return rows
            take = min(rem, width - 1 - start)
            row[start : start + take] = reader[idx : idx + take]
            idx += take
            row[width - 1] = Command.DOWN
        else:
            row[width - 1] = Command.LEFT
            if rem <= width - 2 - target_x:
                for offset in range(rem):
                    row[width - 2 - offset] = reader[idx + offset]
                row[target_x] = Command.DOWN
                rows.append(row)
                return rows
            take = min(rem, width - 2)
            for offset in range(take):
                row[width - 2 - offset] = reader[idx + offset]
            idx += take
            row[0] = Command.DOWN
        rows.append(row)
        row_index += 1


def _bifunge_tree(truth_table: str) -> str:
    """Emit a loop-less playfield with one output path per final pair."""
    reader, table = _reader(truth_table)
    n = len(table).bit_length() - 1
    if not n:
        reader.extend((_DIGITS[int(table[0])], *_TAIL))
        return _render([reader])

    x_radius = 1 << (n // 2)
    height = _PAIR_BAND << ((n - 1) // 2)
    top = len(reader) + 1
    grid = [bytearray(2 * x_radius) for _ in range(top + height - 1)]
    reader_x = 0 if n % 2 else x_radius
    grid[0][reader_x] = Command.DOWN
    for y, command in enumerate(reader, 1):
        grid[y][reader_x] = command

    def entry(top: int, height: int) -> int:
        # Put each vertical split in the gap just before its lower half.
        # The output paths above it run down and stop before that row.
        return top + (height // 2 - 1 if height > _PAIR_BAND else 0)

    if n % 2:
        grid[entry(top, height)][0] = Command.RIGHT

    def place(x: int, top: int, rx: int, height: int, depth: int, index: int) -> None:
        y = entry(top, height)
        if depth == n - 1:
            # The stack pops inputs in reverse: the first input survives.
            pair = table[index] + table[index | (1 << depth)]
            for offset, opcode in enumerate((Command.DOWN, _PAIR_RESULT[pair], *_TAIL)):
                grid[y + offset][x] = opcode
            return
        if (n - depth) % 2:
            grid[y][x] = Command.VERTICAL
            half = height // 2
            place(x, top + half, rx, half, depth + 1, index)
            place(x, top, rx, half, depth + 1, index | (1 << depth))
        else:
            grid[y][x] = Command.HORIZONTAL
            half = rx // 2
            place(x + half, top, half, height, depth + 1, index)
            place(x - half, top, half, height, depth + 1, index | (1 << depth))

    place(x_radius, top, x_radius, height, 0, 0)
    return _render(grid)


def _quad_ops(answers: str) -> tuple[Command, ...]:
    """Ops leaving ``answers[2y + x]`` on top of a stack ending ``y, x``.

    With x on top, f depends on y as y XOR g0(x), or one half is constant
    and f is y AND g1(x), y OR g0(x) or their complements by De Morgan;
    g of x is no op or NOT.  Every case takes at most three ops.
    """
    g0, g1 = answers[:2], answers[2:]
    flip = {"01": (), "10": (Command.NOT,)}
    if g0 == g1:
        result = _PAIR_RESULT[g0]
        return () if result == Command.NOP else (result,)
    if g0 == "".join("10"[int(b)] for b in g1):
        constant = {"00": (Command.ZERO, Command.AND), "11": (Command.ONE, Command.OR)}
        return (*flip.get(g0, constant.get(g0, ())), Command.XOR)
    if g0 == "00":
        return (*flip[g1], Command.AND)
    if g0 == "11":
        return (*flip["01" if g1 == "10" else "10"], Command.AND, Command.NOT)
    if g1 == "11":
        return (*flip[g0], Command.OR)
    return (*flip["01" if g0 == "10" else "10"], Command.OR, Command.NOT)


def _bifunge_shared_tree(truth_table: str, *, quad: bool = False) -> str:
    """Emit a loop-less playfield sharing one bottom output tail across all leaves.

    ``quad`` ends the tree a level early: each leaf maps the last two
    inputs left on the stack through :func:`_quad_ops`, six rows for four
    entries against two pair leaves' eight.
    """
    reader, table = _reader(truth_table)
    if quad and len(table) < 4:
        return _bifunge_shared_tree(truth_table)
    if len(table) == 1:
        reader.extend((_DIGITS[int(table[0])], *_TAIL))
        return _render([reader])
    return _render(_shared_tree(reader, table, quad=quad))


def _bifunge_halves(tables: Sequence[str]) -> str:
    """Stack a tree a table, each leaving its answer to the one below.

    That answer is the only bit on the stack, where the next tree's reader
    would have pushed its first input.
    """
    grid: list[bytearray] = []
    for at, bits in enumerate(tables):
        reader, table = _reader(bits)
        entered, leave = at > 0, at + 1 < len(tables)
        if entered:
            del reader[: len(_READ)]
        grid += min(
            (
                _shared_tree(reader, table, quad=quad, entered=entered, leave=leave)
                for quad in (False, True)
            ),
            key=_cells,
        )
    return _render(grid)


def _cells(grid: list[bytearray]) -> int:
    return len(grid) * max(map(len, grid))


def _shared_tree(
    reader: bytearray,
    table: str,
    *,
    quad: bool,
    entered: bool = False,
    leave: bool = False,
) -> list[bytearray]:
    """The grid of :func:`_bifunge_shared_tree` for a table of essential inputs.

    ``entered``: the pointer comes down column 0.  ``leave``: it goes on down
    column 0, the answer on the stack, instead of printing.
    """
    n = len(table).bit_length() - 1
    levels = n - quad
    band = _SHARED_BAND + 2 * quad
    x_radius = 1 << (levels // 2)
    height = band << ((levels - 1) // 2)
    width = max(2 * x_radius + 1, len(_TAIL) + 1)
    reader_x = 0 if levels % 2 else x_radius
    reader_rows = _snake_reader(reader, width, reader_x, entered=entered)
    top = len(reader_rows)
    grid = reader_rows + [bytearray(width) for _ in range(height)]

    def entry(top: int, height: int) -> int:
        # Put each vertical split in the gap just before its lower half.
        return top + (height // 2 - 1 if height > band else 0)

    if levels % 2:
        grid[entry(top, height)][0] = Command.RIGHT

    tail_col = width - 1
    # Only upper halves' splits use a band's last row, so the tail takes
    # the lowest band's.
    bottom = top + height - 1
    grid[bottom][tail_col] = Command.LEFT
    for offset, opcode in enumerate(() if leave else _TAIL, 1):
        grid[bottom][tail_col - offset] = opcode
    if leave:
        grid[bottom][0] = Command.DOWN

    def place(x: int, top: int, rx: int, height: int, depth: int, index: int) -> None:
        y = entry(top, height)
        if depth == levels - 1:
            # The stack pops inputs in reverse: the first input survives.
            if quad:
                lo, hi = 1 << depth, 1 << (depth + 1)
                ops = _quad_ops(
                    "".join(table[index | y_ | x_] for y_ in (0, hi) for x_ in (0, lo))
                )
            else:
                ops = (_PAIR_RESULT[table[index] + table[index | (1 << depth)]],)
            grid[y][x] = Command.DOWN
            for offset, opcode in enumerate(ops, 1):
                grid[y + offset][x] = opcode
            grid[y + band - 2][x] = Command.RIGHT
            grid[y + band - 2][tail_col] = Command.DOWN
            return
        if (levels - depth) % 2:
            grid[y][x] = Command.VERTICAL
            half = height // 2
            place(x, top + half, rx, half, depth + 1, index)
            place(x, top, rx, half, depth + 1, index | (1 << depth))
        else:
            grid[y][x] = Command.HORIZONTAL
            half = rx // 2
            place(x + half, top, half, height, depth + 1, index)
            place(x - half, top, half, height, depth + 1, index | (1 << depth))

    place(x_radius, top, x_radius, height, 0, 0)
    return grid


_DROP = (Command.ZERO, Command.AND, Command.OR)
type _Cells = dict[tuple[int, int], int]


def _bifunge_chunks(truth_table: str, m: int) -> str | None:
    """Push each top leaf's 2^m table bits in one run; a shared mux selects.

    Two interleaved combs over the first ``u - m`` essential inputs feed the
    mux, which reads the rest (:func:`_chunk_mux`).  Bits below the selected
    half are never read again, so the drops leave them.  None when an ignored
    input between mux inputs would overflow a stage row.
    """
    n = _validate_truth_table(truth_table)
    weights, table = input_weights(truth_table, n)
    essential = [i for i, weight in enumerate(weights) if weight]
    front = len(essential) - m
    if m < 1 or front < 1:
        return None
    split = essential[front - 1] + 1
    reader = bytearray(
        command for w in weights[:split] for command in (_READ if w else _DISCARD)
    )
    if not weights[0]:
        reader[len(_DISCARD) - 1] = Command.NOP
    lane = 2 * front + 1 + (1 << m)
    # Each later input is read on its stage row before its branch; ignored
    # ones between are discarded there, trailing ones before the tail.
    stages: list[bytes] = []
    pending = b""
    for weight in weights[split:]:
        pending += bytes(_READ if weight else _DISCARD)
        if weight:
            stages.append(pending)
            pending = b""
    # The drop snake needs a column past the branch to turn in.
    if any(len(seq) + 3 > lane for seq in stages):
        return None
    cells: _Cells = {}
    reader_rows = _snake_reader(reader, lane + 1, 1)
    for y, row in enumerate(reader_rows):
        cells.update(((y, x), c) for x, c in enumerate(row) if c)
    base = len(reader_rows) + 1
    _chunk_comb(cells, table, m, front, base, lane)
    end = _chunk_mux(cells, stages, base + (1 << front), m, lane)
    cells[end + 1, 0] = Command.RIGHT
    _snake(cells, pending + bytes(_TAIL), end + 1, 1, lane)
    grid = [bytearray() for _ in range(max(y for y, _ in cells) + 1)]
    for (y, x), command in cells.items():
        row = grid[y]
        row.extend(bytes(max(0, x + 1 - len(row))))
        row[x] = command
    return _render([row or bytearray(1) for row in grid])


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
    """
    cells[y, 0] = Command.DOWN
    half = 1 << (m - 1)
    for seq in stages:
        y += 1
        cells[y, 0] = Command.RIGHT
        cells.update(((y, x), c) for x, c in enumerate(seq, 1))
        branch = len(seq) + 1
        cells[y, branch] = Command.DOWN
        y += 1
        cells[y, branch] = Command.HORIZONTAL
        cells[y, 0] = Command.DOWN
        y, x, dx = _snake(cells, bytes(_DROP) * half, y, branch + 1, lane)
        if dx > 0:
            cells[y, x] = Command.DOWN
            y += 1
            cells[y, x] = Command.LEFT
        cells[y, 0] = Command.DOWN
        half //= 2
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
