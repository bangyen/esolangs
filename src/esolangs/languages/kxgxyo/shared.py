"""kxgxyo shared route: the node id is a stack value, merged level by level.

The stack holds ``[R..., s]``: a reservoir ``R`` of zeros under the id
``s`` of the current subtable.  A level reads its input ``b`` into a
point ``p = s + b`` (``a x``, when no two ids are adjacent) or ``2s + b``
(``g x a x``).  Points whose children are equal then merge, one merge a

    g k -c x z o k w x k 0 r x      (s += w unless s == c)

The character read is 48 plus ``b``: that 48 stays in the ids, or a
``k -48 x`` a level takes it off, whichever is shorter over the program.
In a merge ``c`` stays put while every other point moves by ``w``, landing
the one at ``c - w`` on it.  Each merge leaves its loop past one zero test, which
the page does not say pops: under a peek the closing ``x`` adds that zero
to ``s``; under a pop it adds the reservoir's top zero, and the reservoir
holds one zero a merge.  The top is ``s`` either way.  After the last
level the two answers sit at ``v`` and ``v + 1``; ``k 48-v x g y z r``
(``g y z r`` at 48) prints and spins.  The ids, the shifts and the
subtraction come from signed literals (``k -3``): the page's ``k n`` pushes an integer.

Size:
    a merge is 24 chars plus its two literals, and 2 more for its
    reservoir zero; a level of ``m`` subtables with ``m'`` children makes
    ``2m - m'`` merges, and the last level at most one more to set the
    answers side by side.  mod3_narrow n=16: 1,509 chars (45 merges).
"""

from __future__ import annotations

from itertools import pairwise

from esolangs.generation.helpers import subtree_ids


def merge(c: int, w: int) -> str:
    """Return the code adding ``w`` to a top that is not ``c``."""
    return f"g k {-c} x z o k {w} x k 0 r x"


def _merge_level(points: dict[int, int]) -> tuple[list[str], dict[int, int]]:
    """Merge each child's points into one; return the merges and child -> id.

    A merge shifts every point but ``c`` by ``w``: the global shift grows by
    ``w`` and ``c``'s value relative to it drops by ``w``, so either side of a
    pair can survive.  The side kept is the one leaving the shift smaller.
    """
    by_child: dict[int, list[int]] = {}
    for value, child in points.items():
        by_child.setdefault(child, []).append(value)
    merges: list[str] = []
    shift = 0
    kept: dict[int, int] = {}
    for child, values in by_child.items():
        values.sort()
        survivor = values[0]
        for other in values[1:]:
            gap = other - survivor
            if abs(shift + gap) <= abs(shift - gap):
                merges.append(merge(other + shift, gap))
                shift += gap
            else:
                merges.append(merge(survivor + shift, -gap))
                shift -= gap
                survivor = other
        kept[child] = survivor
    return merges, {child: value + shift for child, value in kept.items()}


def shared_kxgxyo(truth_table: str) -> str:
    """Return the shared-route program for ``truth_table``.

    The ids either keep the 48 each read adds or shed it at every level.
    """
    return min(
        _shared(truth_table, shed=False), _shared(truth_table, shed=True), key=len
    )


def _shared(truth_table: str, *, shed: bool) -> str:
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    body: list[str] = []
    value = {ids[0][0]: 0}
    merges = 0
    for depth in range(n):
        level = ids[depth]
        below = ids[depth + 1]
        ordered = sorted(value.values())
        if depth == 0:
            body.append("a")
            scale = 1
        elif any(b - a == 1 for a, b in pairwise(ordered)):
            body.append("g x a x")
            scale = 2
        else:
            body.append("a x")
            scale = 1
        points: dict[int, int] = {}
        offset = 0 if shed and depth < n - 1 else 48
        if not offset:
            body.append("k -48 x")
        for k, node in enumerate(level):
            base = scale * value[node] + offset
            points[base] = below[2 * k]
            points[base + 1] = below[2 * k + 1]
        steps, value = _merge_level(points)
        if depth == n - 1 and len(value) == 2 and value[1] != value[0] + 1:
            zero, one = value[0], value[1]
            # Move one answer next to the other, whichever literal is shorter.
            low, high = merge(one, one - 1 - zero), merge(zero, zero + 1 - one)
            if len(low) <= len(high):
                steps.append(low)
                value = {0: one - 1, 1: one}
            else:
                steps.append(high)
                value = {0: zero, 1: zero + 1}
        body.extend(steps)
        merges += len(steps)
    zero = value[0] if 0 in value else value[1] - 1
    if zero != 48:
        body.append(f"k {48 - zero} x")
    body.append("g y z r")
    reservoir = ["k 0", *["g"] * (merges - 1)] if merges else []
    return " ".join([*reservoir, *body])
