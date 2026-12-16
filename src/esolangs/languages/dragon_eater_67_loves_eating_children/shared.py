"""!dragon!eater!67!loves!eating!children! shared route: a one-hot queue a level.

The start queue holds one queue X whose entries are empty but one, the
hot entry, a queue holding an empty queue.  For the current subtable's
index i the hot entry sits at position 2i + 1.  A level builds the
input's marker M in front of X (``!.v!``, the slot, ``^``), and a one
rotates X by one (``[,v.^!.],``), so the hot entry sits at 2i for a one
and 2i + 1 for a zero.  The level then enters X and tests each position
in turn (``[...]``, ``.`` between).  The hot position's body drops the
hot entry for an empty one, which ends the loop, and builds the child's
X beside the old one: 2c + 1 empty entries after a hot one, rotated to
the back.  X is cyclic, so a shorter X still matches first at its hot
position.  The old X is then dropped (``^,``).  At the last level the
child's queue is empty for a one and holds an empty queue for a zero, so
the dump starts ``[[]`` or ``[[[``.

Size:
    a level's body for each point spells its child's index, so a level
    costs about 2m(18 + m') for m subtables and m' children: quadratic in a
    level's width, poly n on narrow tables (mod3_narrow n=16: 2,041 chars
    against 655,650 for the tree).
"""

from __future__ import annotations

from functools import lru_cache

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import subtree_ids
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)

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


def _body(target: int, *, last: bool) -> str:
    """Swap the hot entry for an empty one and build the child's queue beside X."""
    if last:
        build = "" if target == 1 else "!v!^"
    else:
        build = "!v!^" + "!" * (2 * target + 1) + "."
    return ("[,!^!.v" + build + "^.v]").replace("v^", "")


def shared_dragon(truth_table: str, beat: int | None = None) -> TemplateLayout | None:
    """The shared-route template; None for a constant or from ``beat`` chars.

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
    # S = [X], X = [E, hot]: the root's index 0 at position 1.
    tokens: list[TemplateToken] = ["!v!v!^!.^"]
    size = 0
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1
        tokens += ["!.v!", _SLOT, "^[,v.^!.],v"]
        points: dict[int, int] = {}
        for node, (zero, one) in level.items():
            i = index[depth][node]
            points[2 * i] = one if last else index[depth + 1][one]
            points[2 * i + 1] = zero if last else index[depth + 1][zero]
        scan = []
        for p in range(max(points) + 1):
            scan.append(_body(points[p], last=last) if p in points else "")
            size += len(scan[-1])
            if beat is not None and size >= beat:
                return None
        tokens.append(".".join(scan) + "^,")
    return layout_fragments(tuple(tokens))


@lru_cache(maxsize=4)
def shared_bounds(template: str) -> tuple[int, int]:
    """Exact worst steps and written bits of a shared template over all rows.

    Runs every row in lockstep with the interpreter's own transition.  The
    sources for zero and one inputs differ only at the slots, each run
    once, where a row takes its bit's command.  Rows whose state agrees
    merge, and a merged state keeps every undominated vector of
    per-component peaks: cursor, rendered queue and rendered parents.  The
    dump adds a step and the printed flag's bit.
    """
    from esolangs.languages.dragon_eater_67_loves_eating_children.interpreter import (
        _EMPTY,
        _advance,
        _parse,
        _State,
    )

    variants = [_parse(template.replace(TEMPLATE_CHAR, PAIR[bit])) for bit in (0, 1)]
    zero, pairs, _ = variants[0]
    one = variants[1][0]

    # Rendered lengths, memoized on the persistent cells: re-rendering every
    # state took 280 s on an n=11 chunked tree.
    sizes: dict[int, tuple[object, int]] = {}

    def cons(cell: object) -> int:
        todo, total = [], 0
        while cell is not None and id(cell) not in sizes:
            todo.append(cell)
            cell = cell[1]  # type: ignore[index]
        total = 0 if cell is None else sizes[id(cell)][1]
        for c in reversed(todo):
            total += queue(c[0])  # type: ignore[index]
            sizes[id(c)] = (c, total)
        return total

    def queue(q: object) -> int:
        hit = sizes.get(id(q))
        if hit is None or hit[0] is not q:
            hit = sizes[id(q)] = (q, 2 + cons(q[0]) + cons(q[1]))  # type: ignore[index]
        return hit[1]

    def frames(context: object) -> int:
        todo = []
        while context is not None and id(context) not in sizes:
            todo.append(context)
            context = context[1]  # type: ignore[index]
        total = 0 if context is None else sizes[id(context)][1]
        for c in reversed(todo):
            total += queue(c[0])  # type: ignore[index]
            sizes[id(c)] = (c, total)
        return total

    def parts(state: _State) -> _Peaks:
        ind, focus, context = state
        return ind.bit_length() or 1, 8 * queue(focus), 8 * frames(context)

    start: _State = (0, _EMPTY, None)
    front: dict[_State, set[_Peaks]] = {start: {parts(start)}}
    steps = worst = widest = 0
    while front:
        later: dict[_State, set[_Peaks]] = {}
        for state, peaks in front.items():
            ind = state[0]
            if ind >= len(zero):
                worst = steps + 1
                widest = max(widest, 1 + max(map(sum, peaks)))
                continue
            for code in (zero, one) if zero[ind] != one[ind] else (zero,):
                after = _advance(state, code, pairs)
                now = parts(after)
                merged = later.setdefault(after, set())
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
