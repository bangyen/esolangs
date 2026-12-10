"""Caballo shared route: the top of the stack names the subtable.

The input stack holds the inputs, the first on top.  The route pushes
``s = 0``, the root's index, above them.  Each level swaps the input to
the top (``2``) and sums two arms that keep their bit's rows and pop
the input, as the tree's selectors do: ``(p+dp-)`` for a zero, ``dp``
for a one.  An arm then sums one branch per subtable: it decrements
``s`` by the subtable's index and keeps the zeros (``(1+di-)``, the
wiki's keep-iff-zero), so only
the branch whose index matches survives, and that branch increments the
zero to the child's index.  Signed weights cancel every other stack.  At
the last level the child is the answer, ``[]`` or ``[1]``.

Size:
    each branch spells its subtable's index and its child's, so a level of
    m subtables costs about m(m + m' + 16): quadratic in a level's width,
    poly n on narrow tables (mod3_narrow n=16: 1,259 chars against 409,608
    for the tree).
"""

from __future__ import annotations

from esolangs.generation.helpers import subtree_ids

#: Keep a stack iff its top is zero: the identity minus the ones ``d`` keeps.
_ZERO = "(1+di-)"
#: Keep the stacks whose input is the arm's bit and pop it, as the tree does.
_ARMS = ("(p+dp-)", "dp")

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


def shared_caballo(truth_table: str, beat: int | None = None) -> str | None:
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
    out = ["q"]
    size = 0
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1
        arms = []
        for bit in (0, 1):
            branches = []
            for node in sorted(level, key=index[depth].__getitem__):
                child = level[node][bit]
                target = child if last else index[depth + 1][child]
                branches.append("d" * index[depth][node] + _ZERO + "i" * target)
                size += len(branches[-1])
                if beat is not None and size >= beat:
                    return None
            arms.append(_ARMS[bit] + "(" + "+".join(branches) + ")")
        out.append("2(" + "+".join(arms) + ")")
    return "".join(out)


def _bits(value: object) -> int:
    """Written bits of a snapshot value: integer widths, 8 a character."""
    if value is None:
        return 0
    if isinstance(value, int):
        return (value.bit_length() or 1) + (value < 0)
    if isinstance(value, str):
        return 8 * len(value)
    assert isinstance(value, tuple)
    return sum(map(_bits, value))


def shared_bounds(program: str, n: int) -> tuple[int, int]:
    """Exact worst steps and written bits of ``program`` over all rows.

    Runs every row in lockstep with the interpreter's own transition,
    merging rows whose state agrees (each level pops its input, so rows
    merge as they go).  A merged state keeps every undominated vector of
    per-component peaks: frames and distribution.  The last step draws and
    prints, adding the stopped flag's bit.
    """
    from esolangs.languages.caballo.interpreter import _advance, _State, _strip, parse

    code = parse(program)

    def parts(state: _State) -> tuple[int, int]:
        return _bits(state.frames), _bits(state.mapping)

    front: dict[_State, set[tuple[int, int]]] = {}
    for row in range(1 << n):
        stack = _strip(tuple(row >> (n - 1 - k) & 1 for k in range(n)))
        start = _State((("seq", 0, 0),), ((stack, 1),))
        front.setdefault(start, set()).add(parts(start))
    steps = worst = widest = 0
    while front:
        steps += 1
        later: dict[_State, set[tuple[int, int]]] = {}
        for state, peaks in front.items():
            after = _advance(state, code)
            now = parts(after)
            grown = {(max(p[0], now[0]), max(p[1], now[1])) for p in peaks}
            if not after.frames:
                worst = steps
                widest = max(widest, 1 + max(map(sum, grown)))
                continue
            later.setdefault(after, set()).update(grown)
        front = {
            key: {
                p
                for p in peaks
                if not any(q != p and all(map(int.__ge__, q, p)) for q in peaks)
            }
            for key, peaks in later.items()
        }
    return worst, widest
