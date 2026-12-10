"""Taglate shared route: the inputs as bits up front, two one-hot regions.

The seed holds n ``0`` characters (48), then two regions of ``L`` cells
(the widest level, at least 2), each followed by a 48.  The first
region starts one-hot at cell 0, the root's index; the other is zero.
Each input is read, rotated in front of a 48 and subtracted (``b``), so
after the reads the queue starts with the input bits in order.  A level
uses one region as the current subtable's index and writes the child's
index into the other, hot at that cell.  It branches on its bit: a one
(``gy j ... gz``) moves the zeroed bit behind and scans the current
region's cells for the one children, a zero then drops the bit (``f``)
and scans for the zero children.  A scanned cell's body (``gy ... gz``)
runs only on the hot cell: ``j`` zeroes it, a rotation reaches the
child's cell, ``j`` makes it 1, and a rotation through the rest of the
queue returns, so the loop ends on the zeroed cell and every row keeps
the same phase.  At the last level the child cell is ``L - 2`` for a
zero and ``L - 1`` for a one, so the last cell plus the 48 behind it
is the answer's character.

Size:
    each body rotates once through the queue, the bits and both regions:
    about 2m(n + 2L) chars a level of m subtables, quadratic in a level's
    width, poly n on narrow tables (mod3_narrow n=16: 2,808 chars against
    199,964 for the lookup).
"""

from __future__ import annotations

from esolangs.generation.helpers import subtree_ids

type _Level = dict[int, tuple[int, int]]
type _Peaks = tuple[int, int, int]


def _levels(truth_table: str) -> tuple[int, list[_Level]]:
    """The root id and, per level, each distinct subtable's two children."""
    ids = subtree_ids(truth_table)
    levels: list[_Level] = []
    for depth in range(len(ids) - 1):
        level: _Level = {}
        below = ids[depth + 1]
        for k, node in enumerate(ids[depth]):
            level.setdefault(node, (below[2 * k], below[2 * k + 1]))
        levels.append(level)
    return ids[0][0], levels


class _Queue:
    """The queue's cells by name, to count the rotations reaching each."""

    def __init__(self, names: list[str]) -> None:
        self.names = names
        self.out: list[str] = []
        self.size = 0

    def emit(self, text: str) -> None:
        self.out.append(text)
        self.size += len(text)

    def rotate(self, count: int) -> None:
        count %= len(self.names)
        self.names = self.names[count:] + self.names[:count]
        self.emit("e" * count)

    def reach(self, name: str) -> None:
        self.rotate(self.names.index(name))

    def combine(self, op: str, name: str) -> None:
        """``op`` pops the front two and queues their result as ``name``."""
        self.emit(op)
        self.names = [*self.names[2:], name]


def _scan(
    queue: _Queue,
    points: dict[tuple[int, int], int],
    bit: int,
    here: list[str],
    there: list[str],
    beat: int | None,
) -> bool:
    """Test each current cell with a ``bit`` child; the hot one marks it.

    False once the queue's commands reach ``beat``.
    """
    for (b, cell), target in sorted(points.items()):
        if b != bit:
            continue
        queue.reach(here[cell])
        size = len(queue.names)
        ahead = (queue.names.index(there[target]) - 1) % size
        queue.emit("gyj" + "e" * ahead + "j" + "e" * (size - ahead - 2) + "gz")
        if beat is not None and queue.size >= beat:
            return False
    return True


def shared_taglate(truth_table: str, beat: int | None = None) -> str | None:
    """The shared-route program; None for a constant or from ``beat`` chars.

    A level is quadratic in its width, so a route that has already lost
    must stop growing.
    """
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    n = len(levels)
    index = [{root: 0}]
    for level in levels[:-1]:
        below: dict[int, int] = {}
        for node in sorted(level, key=index[-1].__getitem__):
            for child in level[node]:
                below.setdefault(child, len(below))
        index.append(below)
    width = max(2, *map(len, index))
    regions = [[f"{r}{i}" for i in range(width)] for r in "xy"]
    seed = "0" * n + ("\1" + "\0" * (width - 1) + "0") + ("\0" * width + "0")
    queue = _Queue([f"c{k}" for k in range(n)] + [*regions[0], "kx", *regions[1], "ky"])
    for k in range(n):
        queue.emit("h")
        queue.names.append("x")
        queue.reach("x")
        queue.combine("b", f"b{k}")
    for depth, level in enumerate(levels):
        last = depth == n - 1
        here, there = regions[depth % 2], regions[1 - depth % 2]
        points: dict[tuple[int, int], int] = {}
        for node, children in level.items():
            for bit, child in enumerate(children):
                target = width - 2 + child if last else index[depth + 1][child]
                points[bit, index[depth][node]] = target

        queue.reach(f"b{depth}")
        queue.emit("gyj")
        queue.names = [*queue.names[1:], "z"]
        if not _scan(queue, points, 1, here, there, beat):
            return None
        queue.reach("z")
        queue.emit("gzf")
        queue.names = queue.names[1:]
        if not _scan(queue, points, 0, here, there, beat):
            return None
    queue.reach(regions[n % 2][width - 1])
    queue.combine("a", "answer")
    queue.reach("answer")
    return seed + "\n" + "".join(queue.out) + "i"


def shared_bounds(program: str) -> tuple[int, int]:
    """Exact worst commands and written bits of ``program`` over all rows.

    Runs every row in lockstep with the interpreter's own transition,
    merging rows whose state agrees (a level consumes its bit, so rows
    merge as they go).  A merged state keeps every undominated vector of
    per-component peaks: queue, instruction and input cursor.
    """
    from esolangs.languages.taglate.interpreter import _advance, _prepare_source

    image = _prepare_source(program.split("\n"))
    tokens, match = image.tokens, image.match

    def bits(value: int) -> int:
        return value.bit_length() or 1

    def parts(queue: tuple[int, ...], ind: int, reads: int) -> _Peaks:
        return sum(map(bits, queue)), bits(ind), bits(reads) if reads else 0

    type Key = tuple[tuple[int, ...], int, int]
    start: Key = (image.queue, 0, 0)
    front: dict[Key, set[_Peaks]] = {start: {parts(image.queue, 0, 0)}}
    steps = worst = widest = 0
    while front:
        later: dict[Key, set[_Peaks]] = {}
        for (queue, ind, reads), peaks in front.items():
            if ind >= len(tokens):
                worst = steps
                widest = max(widest, *map(sum, peaks))
                continue
            tok = tokens[ind]
            for byte in (48, 49) if tok == "h" else (None,):
                after, ind_after = _advance((queue, ind), tok, match, byte)
                now = parts(after, ind_after, reads + (tok == "h"))
                key = (after, ind_after, reads + (tok == "h"))
                merged = later.setdefault(key, set())
                merged.update(
                    (max(p[0], now[0]), max(p[1], now[1]), max(p[2], now[2]))
                    for p in peaks
                )
        front = {
            key: {
                p
                for p in peaks
                if not any(q != p and all(map(int.__ge__, q, p)) for q in peaks)
            }
            for key, peaks in later.items()
        }
        steps += 1
    return worst, widest
