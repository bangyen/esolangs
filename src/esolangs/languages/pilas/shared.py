"""Pilas shared route: line one's stack holds the subtable id ``s``.

Each level reads a byte into a point ``p = s + k*byte - o`` (or
``2s + byte - o``, when every ``k <= 8`` would let two points collide),
the offset ``o`` folded into the read so the points stay near zero.
Points whose children are equal then merge, by the cheaper of two forms
a level.  Absolute, ``:c-{w+1}``, moves each point onto its child's point
nearest zero.  Chained, in increasing order, forwards each point but its
child's last to that child's next point:

    g-:{w+1}        (s -= g, the gap from the last point; s += w on zero)

The ``{`` pops the copy and enters only on zero; the body moves ``s``
onto the next point and pushes 1, which the ``{`` re-entered from ``}``
pops to leave.  An earlier point moved there rides along, so every
point ends on its child's last, and one add restores ``s``.  Literals
come from digits, ``:+`` doublings and digit adds; a negative one is
subtracted.  After the last level the two answers sit at ``z`` and
``z + 1`` (one more move if not), and ``48 - z`` added prints the digit.
Line two idles in ``0{0}`` as in the tree.

Size:
    a merge is ``g-:{w+1}`` with its two gap literals, at least 6 chars;
    a level of ``m`` subtables with ``m'`` children makes ``2m - m'``
    merges.  mod3_narrow n=16: 547 chars; AND: 28n - 15 from n=9.
"""

from __future__ import annotations

from functools import cache
from itertools import pairwise

from esolangs.generation.helpers import subtree_ids

#: Largest byte multiplier ``k`` tried before doubling ``s`` instead.
_MAX_STRIDE = 8
#: Raw points tried as the zero of a level's offset.
_OFFSETS = 8


@cache
def _number(k: int) -> str:
    """Push ``k >= 0``: a digit, a doubling plus a digit, or summed nines."""
    if k <= 9:
        return str(k)
    best = ""
    for digit in range(10):
        half, odd = divmod(k - digit, 2)
        if odd or half < 1:
            continue
        code = _number(half) + ":+" + (f"{digit}+" if digit else "")
        if not best or len(code) < len(best):
            best = code
    if k <= 81:
        nines, rest = divmod(k, 9)
        code = "9" + "9+" * (nines - 1) + (f"{rest}+" if rest else "")
        best = min(best, code, key=len)
    return best


def _add(k: int) -> str:
    """Add ``k`` to the top (nothing for zero)."""
    if not k:
        return ""
    return _number(k) + "+" if k > 0 else _number(-k) + "-"


@cache
def _times(k: int) -> str:
    """Multiply the top by ``k >= 1``: duplicate and add, or double."""
    if k == 1:
        return ""
    best = ":" + _times(k - 1) + "+"
    if k % 2 == 0:
        best = min(best, _times(k // 2) + ":+", key=len)
    return best


def _move(c: int, target: int) -> str:
    """Move ``s`` from ``c`` to ``target``; any other ``s`` stays."""
    return ":" + _add(-c) + "{" + _add(target - c) + "1}"


type _Level = dict[int, tuple[int, int]]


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


def _absolute(by_child: dict[int, list[int]]) -> tuple[list[str], dict[int, int]]:
    """Move each point onto its child's point nearest zero."""
    code: list[str] = []
    kept: dict[int, int] = {}
    for child, points in by_child.items():
        survivor = min(points, key=lambda p: (abs(p), p))
        code.extend(_move(p, survivor) for p in sorted(points) if p != survivor)
        kept[child] = survivor
    return code, kept


def _chained(by_child: dict[int, list[int]]) -> tuple[list[str], dict[int, int]]:
    """Forward each point to its child's next, shifting by gaps.

    Positions cost log m doublings a merge, T log T in all; gaps between
    sorted points stay small.  Random 1847: 2.2x at n=12, 2.7x at n=16.
    """
    forward = {
        a: b for points in by_child.values() for a, b in pairwise(sorted(points))
    }
    code: list[str] = []
    at = 0
    for point in sorted(forward):
        code.append(_add(at - point) + ":{" + _add(forward[point] - point) + "1}")
        at = point
    code.append(_add(at))
    return code, {child: max(points) for child, points in by_child.items()}


def _step(
    value: dict[int, int], level: _Level, *, first: bool, scale: int, k: int
) -> tuple[int, list[str], dict[int, int]]:
    """The cheapest level over a few offsets and both merge forms."""
    raw: dict[int, int] = {}
    for node, (zero, one) in level.items():
        raw[scale * value[node]] = zero
        raw[scale * value[node] + k] = one
    best: tuple[int, list[str], dict[int, int]] | None = None
    # The first byte is left as read: there is no s to fold it into.
    for c in [None] if first else sorted(raw)[:_OFFSETS]:
        if c is None:
            shift, head = 48 * k, "," + _times(k)
        else:
            double = ":+" if scale == 2 else ""
            shift = -c
            head = double + "," + _times(k) + _add(-(48 * k + c)) + "+"
        by_child: dict[int, list[int]] = {}
        for point, child in raw.items():
            by_child.setdefault(child, []).append(point + shift)
        for code, kept in (_absolute(by_child), _chained(by_child)):
            cost = len(head) + sum(map(len, code))
            if best is None or cost < best[0]:
                best = (cost, [head, *code], kept)
    assert best is not None
    return best


def _route(root: int, levels: list[_Level], mode: str, *, printed: bool = True) -> str:
    """One stride policy: ``k`` strides, doubling, or the cheaper per level.

    Unless ``printed``, line one is left with the answer's bit on top.
    """
    value = {root: 0}
    body: list[str] = []
    for depth, level in enumerate(levels):
        held = set(value.values())

        def collides(gap: int, held: set[int] = held) -> bool:
            return any(v + gap in held for v in held)

        k = next((g for g in range(1, _MAX_STRIDE + 1) if not collides(g)), 0)
        options = []
        if mode != "double" and k:
            options.append((1, k))
        if mode != "stride" or not options:
            options.append((2 if collides(1) else 1, 1))
        _, code, value = min(
            (
                _step(value, level, first=depth == 0, scale=scale, k=stride)
                for scale, stride in options
            ),
            key=lambda step: step[0],
        )
        body += code
    zero, one = value[0], value[1]
    if one != zero + 1:
        body.append(_move(one, zero + 1))
    if not printed:
        return "".join(body) + _add(-zero)
    body.append(_add(48 - zero) + ".")
    return "".join(body) + "\n0{0}"


def shared_pilas(truth_table: str) -> str | None:
    """The shortest shared-route program, or None for a constant table."""
    root, levels = _levels(truth_table)
    if root < 2:
        return None
    routes = (_route(root, levels, mode) for mode in ("stride", "double", "both"))
    return min(routes, key=len)


def shared_bit(table: str) -> str:
    """The shortest code leaving a nonconstant ``table``'s bit on top."""
    root, levels = _levels(table)
    routes = (
        _route(root, levels, mode, printed=False)
        for mode in ("stride", "double", "both")
    )
    return min(routes, key=len)


def _bits(value: int) -> int:
    return (abs(value).bit_length() or 1) + (value < 0)


def shared_bounds(program: str) -> tuple[int, int]:
    """Exact worst commands and written bits of ``program`` over all rows.

    Runs every row in lockstep with the interpreter's own transition,
    merging rows whose whole state agrees.  Written bits are the sum of
    per-component peaks (stacks, pointers, turn, input cursor), so a merged
    state keeps every undominated peak vector of the rows reaching it.
    """
    from esolangs.languages.pilas.interpreter import _advance, _Core, _parse
    from esolangs.runtime._linked_stack import values

    lines, jumps = _parse(program)

    def parts(core: _Core, reads: int) -> tuple[int, int, int, int]:
        ips, stacks, turn = core
        stack = sum(_bits(v) for s in stacks for v in values(s))
        return stack, _bits(ips[0]) + _bits(ips[1]), _bits(turn), _bits(reads)

    start: _Core = ((0, 0), (None, None), 0)
    front = {(start, 0): {parts(start, 0)}}
    steps = worst = widest = 0
    while front:
        later: dict[tuple[_Core, int], set[tuple[int, int, int, int]]] = {}
        for (core, reads), peaks in front.items():
            ips, _, me = core
            if ips[0] >= len(lines[0]) or ips[1] >= len(lines[1]):
                worst = steps
                widest = max(widest, *map(sum, peaks))
                continue
            read = lines[me][ips[me]] == ","
            for byte in (48, 49) if read else (None,):
                after = _advance(core, lines, jumps, byte)[0]
                now = parts(after, reads + read)
                merged = later.setdefault((after, reads + read), set())
                merged.update(
                    (
                        max(p[0], now[0]),
                        max(p[1], now[1]),
                        max(p[2], now[2]),
                        max(p[3], now[3]),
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
