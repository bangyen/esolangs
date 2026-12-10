"""Unsquare shared route: the stack's one entry names the subtable.

The stack holds ``s``, twice the subtable's index in its level, offset by
twice the widest level's count on odd levels so a level's targets never
collide with its own points.  A level reads its input, subtracts 2 from
it until the accumulator is the bit (``>-<``), and runs the one or zero
branch (``x>...IA<x->...OA<``, as the lookup's branching reads do).  A
branch is a sequence of moves, one per subtable whose child differs from
it: push the target ``t``, bring ``s`` up to the accumulator, subtract
the point ``c``, and when the result is nonzero swap ``t`` under and drop
it, so ``s`` stays; then pop the top into ``s``'s place.  At the last
level the targets are the answer's character codes 48 and 49, so ``o``
prints the top.

Size:
    one move a subtable and bit, its literals linear in the level's width:
    quadratic in a level's width, poly n on narrow tables (mod3_narrow n=16:
    2,100 chars against 67,694 for the lookup).
"""

from __future__ import annotations

from esolangs.generation.helpers import subtree_ids

type _Level = dict[int, tuple[int, int]]
type _Peaks = tuple[int, int, int, int, int]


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


def _push(value: int) -> str:
    """Push ``value`` through the accumulator: ``O``/``I`` then ``+`` by twos."""
    if value % 2:
        return "IA" + "+" * ((value - 1) // 2) + "P"
    return "OA" + "+" * (value // 2) + "P"


def _move(point: int, target: int) -> str:
    """Stack ``[s]`` becomes ``[target]`` when ``s == point``, else stays."""
    return _push(target) + "SAPS" + "-" * (point // 2) + ">SOA<SA"


def shared_unsquare(truth_table: str, beat: int | None = None) -> str | None:
    """The shared-route program; None for a constant or from ``beat`` chars.

    A level is quadratic in its width, so a route that has already lost
    must stop growing.
    """
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    index = [{root: 0}]
    for level in levels[:-1]:
        below: dict[int, int] = {}
        for node in sorted(level, key=index[-1].__getitem__):
            for child in level[node]:
                below.setdefault(child, len(below))
        index.append(below)
    width = max(map(len, index))

    def value(depth: int, node: int) -> int:
        return 2 * (index[depth][node] + width * (depth % 2))

    out = ["O"]
    size = 0
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1
        branch = []
        # Moves run in turn, so a target must not be a later move's point.
        # Levels alternate offsets, so only the answer code 48 (points are
        # even) can be one: at the last level the point-48 move runs first.
        order = sorted(level, key=index[depth].__getitem__)
        if last:
            order.sort(key=lambda node: value(depth, node) != 48)
        for bit in (0, 1):
            moves = []
            for node in order:
                point = value(depth, node)
                child = level[node][bit]
                target = 48 + child if last else value(depth + 1, child)
                if point != target:
                    moves.append(_move(point, target))
                    size += len(moves[-1])
                    if beat is not None and size >= beat:
                        return None
            branch.append("".join(moves))
        out.append("iA>-<x>" + branch[1] + "IA<x->" + branch[0] + "OA<")
    return "".join(out) + "o"


def shared_bounds(program: str) -> tuple[int, int]:
    """Exact worst commands and written bits of ``program`` over all rows.

    Runs every row in lockstep with the interpreter's own transition,
    merging rows whose whole state agrees.  Written bits are the sum of
    per-component peaks (cursor, accumulator, stack, jump stack, input
    cursor and reads), so a merged state keeps every undominated peak
    vector of the rows reaching it.
    """
    from esolangs.languages.unsquare.interpreter import _advance, _Core, _partners
    from esolangs.runtime._linked_stack import values

    partners = _partners(program)

    def bits(value: int) -> int:
        return (value.bit_length() or 1) + (value < 0)

    def parts(core: _Core, reads: int) -> _Peaks:
        ind, acc, stack, jumps = core
        return (
            bits(ind),
            bits(acc),
            sum(map(bits, values(stack))),
            sum(map(bits, jumps)),
            2 * bits(reads) if reads else 0,
        )

    start: _Core = (0, 0, None, ())
    front: dict[tuple[_Core, int], set[_Peaks]] = {(start, 0): {parts(start, 0)}}
    steps = worst = widest = 0
    while front:
        later: dict[tuple[_Core, int], set[_Peaks]] = {}
        for (core, reads), peaks in front.items():
            ind = core[0]
            if ind >= len(program):
                worst = steps
                widest = max(widest, *map(sum, peaks))
                continue
            char = program[ind]
            target = partners.get(ind) if char == ">" else None
            read = char == "i"
            for byte in (48, 49) if read else (None,):
                after = _advance(core, program, byte, target)
                now = parts(after, reads + read)
                merged = later.setdefault((after, reads + read), set())
                merged.update(
                    (
                        max(p[0], now[0]),
                        max(p[1], now[1]),
                        max(p[2], now[2]),
                        max(p[3], now[3]),
                        max(p[4], now[4]),
                    )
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
