"""kxgxyo shared route: the node id is a stack value, merged level by level.

The stack holds ``[R..., s]``: a reservoir ``R`` of zeros under the id
``s`` of the current subtable.  A level reads its input byte ``b`` into a
point ``p = s + b`` (``a x``, when no two ids are adjacent) or ``2s + b``
(``g x a x``).  Points whose children are equal then merge, one merge a

    g k -c x z o k w x k 0 r x      (s += w unless s == c)

so ``c`` stays put while every other point moves by ``w``, landing the one
at ``c - w`` on it.  Each merge leaves its loop past one zero test, which
the page does not say pops: under a peek the closing ``x`` adds that zero
to ``s``; under a pop it adds the reservoir's top zero, and the reservoir
holds one zero a merge.  The top is ``s`` either way.  After the last
level the two answers sit at ``v`` and ``v + 1``; ``k 48-v x g y z r``
prints and spins.  The ids, the shifts and the subtraction come from
signed literals (``k -3``): the page's ``k n`` pushes an integer.

Size:
    a merge is 24 chars plus its two literals, and 2 more for its
    reservoir zero; a level of ``m`` subtables with ``m'`` children makes
    ``2m - m'`` merges, and the last level at most one more to set the
    answers side by side.  mod3_narrow n=16: 1,455 chars (45 merges).
"""

from __future__ import annotations

from itertools import pairwise

from esolangs.generation.helpers import subtree_ids


def _merge(c: int, w: int) -> str:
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
                merges.append(_merge(other + shift, gap))
                shift += gap
            else:
                merges.append(_merge(survivor + shift, -gap))
                shift -= gap
                survivor = other
        kept[child] = survivor
    return merges, {child: value + shift for child, value in kept.items()}


def shared_kxgxyo(truth_table: str) -> str:
    """Return the shared-route program for ``truth_table``."""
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
        for k, node in enumerate(level):
            base = scale * value[node]
            points[base] = below[2 * k]
            points[base + 1] = below[2 * k + 1]
        steps, value = _merge_level(points)
        if depth == n - 1 and len(value) == 2 and value[1] != value[0] + 1:
            zero, one = value[0], value[1]
            # Move one answer next to the other, whichever literal is shorter.
            low, high = _merge(one, one - 1 - zero), _merge(zero, zero + 1 - one)
            if len(low) <= len(high):
                steps.append(low)
                value = {0: one - 1, 1: one}
            else:
                steps.append(high)
                value = {0: zero, 1: zero + 1}
        body.extend(steps)
        merges += len(steps)
    zero = value[0] if 0 in value else value[1] - 1
    body.append(f"k {48 - zero} x g y z r")
    reservoir = ["k 0", *["g"] * (merges - 1)] if merges else []
    return " ".join([*reservoir, *body])


def _width(value: int) -> int:
    return 1 if value == 0 else abs(value).bit_length() + (value < 0)


def stack_bounds(program: str, n: int) -> tuple[int, int] | None:
    """Exact worst steps, and peak stack plus index bits; None for a tree.

    Steps every reachable ``(index, stack, reads)`` state with the
    interpreter's own transition.  Each keeps the most steps, the widest stack
    and the highest index of the rows reaching it (a longest path: before the
    closing ``z r`` no state recurs on a row), up to that ``z r``, whose two
    steps return to a state already seen.  A shared program's rows meet again
    at each merge's exit, so its states stay few, and all end at one ``z r``;
    a lookup's stay apart, so each row's maxima are its own.
    """
    from esolangs.languages.kxgxyo.interpreter import _advance, _Core, _parse
    from esolangs.runtime._linked_stack import values

    if not program.startswith("k "):  # a tree starts with a read
        return None
    image = _parse(program)
    start: _Core = (0, None, 0)
    frontier: dict[tuple[_Core, int], tuple[int, int, int]] = {(start, 0): (0, 0, 0)}
    worst = widest = 0
    while frontier:
        # Take the fewest reads, then the lowest index: only a merge's own
        # r jumps back, to a z no other waiting state has passed.
        key = min(frontier, key=lambda k: (k[1], k[0][0]))
        steps, width, high = frontier.pop(key)
        core, reads = key
        if image.ops[core[0]] == "z" and image.ops[core[0] + 1] == "r":
            worst = max(worst, steps + 2)
            widest = max(widest, width + max(high, core[0] + 1).bit_length())
            continue
        if image.ops[core[0]] == "a":
            nxt = [
                (_advance(core, image, byte)[0], reads + 1)
                for byte in ((0, 1) if reads < n else (0,))
            ]
        else:
            nxt = [(_advance(core, image)[0], reads)]
        for state in nxt:
            here = sum(map(_width, values(state[0][1])))
            old = frontier.get(state, (0, 0, 0))
            frontier[state] = (
                max(old[0], steps + 1),
                max(old[1], width, here),
                max(old[2], high, core[0]),
            )
    return worst, widest
