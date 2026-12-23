"""Emblema shared route: ``b`` holds 4 times the subtable index.

Each level has one line.  It sets ``a`` to 1, lets the input's slot add 2
for a one (``++``; ``!!`` is a double swap), and adds ``a`` to ``b`` with
``{!+!}``: the block runs ``a`` times, each pass incrementing ``b``.  So
``b`` becomes the point ``4i + 1`` or ``4i + 3``.  The line then zeroes
``a`` and counts it up through the level's points in order, a mid-line
label after each, jumping where ``a = b`` to the handler of that point's
child; the last point needs no test and is the line's end label.  A
handler line sets ``b`` to the child's ``4i`` (``!*+...+!``) and ends on
the next level's line.  At the last level the labels are the halt lines,
which leave both registers at the answer.  Under the page's other
reading of ``!`` (the values swap, ``a`` stays current) every line does
the same, with the names exchanged.

Size:
    a level line counts to its largest point, ``4m - 1`` for ``m``
    subtables, and its handlers to ``4m'``; poly n on narrow tables
    (narrow_automaton(16, 4, 1): 1,579 chars) and quadratic in a level's width.
"""

from __future__ import annotations

from collections.abc import Sequence

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import subtree_ids
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.emblema.descriptor import PAIR

_SLOT = InputSlot(2, PAIR)
_HALT = {"0": "zr*!*zr", "1": "on*+!*+on"}
_NAME = {0: "zr", 1: "on"}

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


def _line(parts: Sequence[TemplateToken]) -> list[TemplateToken]:
    """Space adjacent labels; every other token is punctuation or a slot."""
    out: list[TemplateToken] = []
    for part in parts:
        if not part:
            continue
        prev = out[-1] if out else None
        if (
            isinstance(prev, str)
            and isinstance(part, str)
            and prev[-1].isalnum()
            and part[0].isalnum()
        ):
            out.append(" ")
        out.append(part)
    return out


def shared_emblema(truth_table: str, beat: int | None = None) -> TemplateLayout | None:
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
    rows: list[list[TemplateToken]] = []
    used: set[int] = set()
    size = 0
    for depth, level in enumerate(levels):
        last = depth == len(levels) - 1

        def target(child: int, *, depth: int = depth, last: bool = last) -> str:
            if last:
                used.add(child)
                return _NAME[child]
            return f"h{depth}x{index[depth + 1][child]}"

        points: dict[int, str] = {}
        for node, (zero, one) in level.items():
            points[4 * index[depth][node] + 1] = target(zero)
            points[4 * index[depth][node] + 3] = target(one)
        order = sorted(points)
        parts: list[TemplateToken] = [f"l{depth}", "*+", _SLOT, "{!+!}*"]
        count = 0
        for point in order[:-1]:
            parts += ["+" * (point - count), points[point]]
            count = point
        rows.append(_line([*parts, points[order[-1]]]))
        if not last:
            for i in index[depth + 1].values():
                handler = [f"h{depth}x{i}", "!*" + "+" * (4 * i) + "!", f"l{depth + 1}"]
                rows.append(_line(handler))
                size += 4 * i
                if beat is not None and size >= beat:
                    return None
    rows += [[_HALT[str(bit)]] for bit in (1, 0) if bit in used]
    tokens: list[TemplateToken] = []
    for row in rows:
        tokens += ["\n", *row] if tokens else row
    return layout_fragments(tuple(tokens))


def shared_bounds(template: str) -> tuple[int, int]:
    """Exact worst steps and written bits of a shared template over all rows.

    Runs every row in lockstep with the interpreter's own transition:
    the source for all-zero and all-one inputs differ only in the slots,
    and a row picks its slot's variant when it reaches it.  Rows whose
    state agrees merge (``b`` names the subtable at each level line), and
    a merged state keeps every undominated vector of per-component peaks:
    line, position, registers, current register, ``r`` and printed.
    """
    from esolangs.languages.emblema.interpreter import _advance, _parse, _State

    def render(bit: int) -> str:
        return template.replace(TEMPLATE_CHAR * 2, PAIR[bit])

    variants = (_parse(render(0)), _parse(render(1)))

    def bits(value: int) -> int:
        return value.bit_length() or 1

    type Peaks = tuple[int, int, int, int, int]

    def parts(state: _State) -> Peaks:
        line, pos, (a, b), cur, r = state
        return bits(line), bits(pos), bits(a) + bits(b), bits(cur), bits(r or 0)

    start: _State = (0, 0, (0, 0), 0, None)
    # A key also carries the variant of the slot a row is halfway through.
    front: dict[tuple[_State, int | None], set[Peaks]] = {(start, None): {parts(start)}}
    steps = worst = widest = 0
    while front:
        later: dict[tuple[_State, int | None], set[Peaks]] = {}
        for (state, inside), peaks in front.items():
            line, pos = state[0], state[1]
            ops, _, tail = variants[0][line]
            if pos == len(ops) and tail == line:
                # The halt step prints; the printed flag adds one bit.
                worst = max(worst, steps + 1)
                widest = max(widest, 1 + max(map(sum, peaks)))
                continue
            differs = pos < len(ops) and ops[pos] != variants[1][line][0][pos]
            choices = (inside,) if inside is not None else (0, 1) if differs else (0,)
            for bit in choices:
                after = _advance(state, variants[bit])
                now = parts(after)
                key = (after, bit if differs and inside is None else None)
                merged = later.setdefault(key, set())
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
