"""The simplest Bifunge generator: a lookup in two steps.

The first half of the inputs pushes a chunk of the answers through two combs,
one from either edge, and the rest pick the chunk's bit,
dropping half each; a 1 passes above the drops.
"""

from esolangs.generation.projection import WeightedLookup
from esolangs.languages.bifunge._commands import Command

C = Command
READ = [C.INPUT] * 8 + [C.XOR] * 7
DIGIT = (C.ZERO, C.ONE)
TAIL = [DIGIT[int(b)] for b in "0001100"] + [C.OUTPUT] * 8 + [C.HALT]


def plain(table: str) -> str:
    n = len(table).bit_length() - 1
    m = n // 2
    front = n - m
    lane = max(2 * front + 1 + (1 << m), 12)
    cells: dict[tuple[int, int], int] = {}

    def snake(ops: list[C], y: int, x: int) -> int:
        """Lay ``ops`` east from (y, x) in columns 1 to lane-1, and come home."""
        dx = 1
        for at in range(len(ops) + 1):
            if x == (lane - 1 if dx > 0 else 1):
                cells[y, x] = C.DOWN
                y, dx = y + 1, -dx
                cells[y, x] = C.RIGHT if dx > 0 else C.LEFT
                x += dx
            if at < len(ops):
                cells[y, x] = ops[at]
                x += dx
        if dx > 0:
            cells[y, x] = C.DOWN
            y += 1
            cells[y, x] = C.LEFT
        return y

    def comb(side: int, depth: int, low: int, high: int, prefix: int) -> None:
        """Send the bit on top up on a 1; the leaves of [low, high) push chunks."""
        middle = (low + high) // 2
        leaf = high - low == 1
        y = base + side + 2 * middle - (not leaf)
        row = {depth: C.LEFT if side else C.RIGHT}
        if leaf:
            chunk = table[prefix << m : (prefix + 1) << m]
            row |= {depth + 2 + at: DIGIT[int(b)] for at, b in enumerate(chunk)}
            row[lane - front] = C.DOWN
        else:
            row[depth + 1] = C.VERTICAL
            comb(side, depth + 1, low, middle, prefix | 2 << depth)
            comb(side, depth + 1, middle, high, prefix)
        cells.update({(y, lane - x if side else x): op for x, op in row.items()})

    y = snake(READ * front, 0, 1)
    cells[y, 1] = C.DOWN
    cells[y + 1, 0] = cells[y + 1, lane] = C.DOWN
    cells[y + 1, 1] = C.HORIZONTAL
    base = y + 2
    for side in (0, 1):
        comb(side, 0, 0, 1 << (front - 1), 1 - side)
    y = base + (1 << front)
    cells[y, front] = cells[y, lane - front] = C.LEFT
    # Each part is one command, or what drops half the bits.
    parts: list[list[C]] = []
    for k in reversed(range(m)):
        parts += [[op] for op in READ]
        parts.append([C.OR] * ((1 << k) - 1) + [C.ZERO, C.AND, C.OR])
    parts += [[op] for op in TAIL]
    bands: list[list[list[C]]] = [[]]
    used = 0
    for part in parts:
        width = len(part) + 2 * (len(part) > 1)
        if used + width >= lane:
            bands.append([])
            used = 0
        bands[-1].append(part)
        used += width
    x, dx, below = 0, 1, False
    for band in bands:
        cells[y, x] = C.DOWN
        forks = any(len(part) > 1 for part in band)
        y += 1 + below + forks
        below = forks
        onward = C.RIGHT if dx > 0 else C.LEFT
        cells[y, x] = onward
        for part in band:
            x += dx
            if len(part) == 1:
                cells[y, x] = part[0]
                continue
            cells[y, x] = C.VERTICAL
            cells[y - 1, x] = cells[y + 1, x] = onward
            for op in part:
                x += dx
                cells[y + 1, x] = op
            x += dx
            cells[y - 1, x], cells[y, x], cells[y + 1, x] = C.DOWN, onward, C.UP
        x = lane if dx > 0 else 0
        dx = -dx
    lines = []
    for row in range(max(at for at, _ in cells) + 1):
        ops = [cells.get((row, x), C.NOP) for x in range(lane + 1)]
        for shift in (2, 0):
            # NOPs are drawn blank.
            pairs = [f"{op >> shift & 3:02b}" if op else "  " for op in ops]
            lines.append("".join(pairs).rstrip(" "))
    return "\n".join(lines)


ROUTES = {
    "constants": ("constant_output", None),
    "ignored inputs": (
        "input_weights",
        lambda table, n: WeightedLookup(tuple(1 << k for k in range(n))[::-1], table),
    ),
    "state walk": ("machine", None),
    "staircase": ("_stair_lookup", None),
    "printing read": ("_prefixed", None),
}
