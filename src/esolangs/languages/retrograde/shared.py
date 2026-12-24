"""Retrograde shared route: a register of index bits beside each input.

Inputs sit ``k + 1`` cells apart, ``k`` the bits of the widest level's
indices; the ``k`` cells between two inputs hold the index of the subtable
reached, written by the level testing one and read by the level testing the
other, so the levels may take the inputs from either end.  The root's
index is 0 and needs no cells.  A level is a trie of conditionals,
``*{{*A}{*B}}``, which runs ``A`` on a one and ``B`` on a zero, both
forward, and restores the tested bit: first on the input, then on the
register's bits until one index remains.  That leaf toggles the child's
index into the next register, which starts zero.  The last level's
child is the answer, one cell after the last input, where the pointer
ends either way.  The tested registers stay on the tape: a reversible machine
cannot forget which subtable it came from, and the dump reads one cell.

Size:
    a level's trie has a leaf per subtable and bit, each a few moves of
    at most 2k cells: about 2m(10 + 3k) chars a level of m subtables,
    poly n on narrow tables (mod3_narrow n=16: 1,352 chars against 480,648
    for the tree).
"""

from __future__ import annotations

from itertools import pairwise

from esolangs._bindings import TEMPLATE_CHAR
from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import read_at
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.retrograde.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)

type _Level = dict[int, tuple[int, int]]
type _Peaks = tuple[int, int, int, int]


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


def _move(start: int, end: int) -> str:
    return ">" * (end - start) if end >= start else "<" * (start - end)


def _cancel(source: str) -> str:
    """Drop adjacent inverse moves."""
    out: list[str] = []
    for c in source:
        if out and out[-1] + c in ("><", "<>"):
            out.pop()
        else:
            out.append(c)
    return "".join(out)


def _branch(one: str, zero: str) -> str:
    """Run ``one`` on a one and ``zero`` on a zero, keeping bit and pointer."""
    one, zero = _cancel(one), _cancel(zero)
    if not one and not zero:
        return ""
    return "*{{*" + one + "}{*" + zero + "}}"


class _Trie:
    """One level's conditionals: the input, then index bits, then a leaf."""

    def __init__(
        self, points: dict[tuple[int, int], int], tested: list[int], written: list[int]
    ) -> None:
        self.points, self.tested, self.written = points, tested, written

    def leaf(self, at: int, target: int) -> str:
        """Toggle ``target``'s one bits into the next register and return."""
        code, here = "", at
        for j, cell in enumerate(self.written):
            if target >> j & 1:
                code += _move(here, cell) + "*"
                here = cell
        return code + _move(here, at)

    def trie(self, at: int, bit: int, left: list[int], j: int) -> str:
        """Split the indices still possible on register bit ``j``."""
        if len(left) == 1:
            return self.leaf(at, self.points[bit, left[0]])
        one = [i for i in left if i >> j & 1]
        zero = [i for i in left if not i >> j & 1]
        if not one or not zero:
            return self.trie(at, bit, one or zero, j + 1)
        cell = self.tested[j]
        code = _branch(
            self.trie(cell, bit, one, j + 1), self.trie(cell, bit, zero, j + 1)
        )
        return _move(at, cell) + code + _move(cell, at)


def shared_retrograde(
    truth_table: str, *, backward: bool = False
) -> TemplateLayout | None:
    """The shared-route template, or None for a constant table.

    ``backward`` has the levels test the inputs last to first;
    ``truth_table`` stays in input order.
    """
    n = len(truth_table).bit_length() - 1
    if backward:
        truth_table = read_at(truth_table, list(range(n))[::-1], n)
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
    k = max(1, *((len(ix) - 1).bit_length() for ix in index))
    stride = k + 1
    tokens: list[TemplateToken] = []
    for depth in range(n):
        tokens += [_INPUT, ">" * stride] if depth < n - 1 else [_INPUT]
    # A level's register lies between its input and the one before it.
    at = [stride * i for i in (range(n)[::-1] if backward else range(n))]
    gap = [min(pair) + 1 for pair in pairwise(at)]
    # One cell past the last input: no register, and nothing is beyond it.
    answer = stride * (n - 1) + 1
    body = [_move(stride * (n - 1), at[0])]
    for depth, level in enumerate(levels):
        last = depth == n - 1
        here = at[depth]
        tested = [gap[depth - 1] + j for j in range(k)] if depth else []
        written = [answer] if last else [gap[depth] + j for j in range(k)]
        points: dict[tuple[int, int], int] = {}
        for node, children in level.items():
            for bit, child in enumerate(children):
                target = child if last else index[depth + 1][child]
                points[bit, index[depth][node]] = target
        trie = _Trie(points, tested, written)
        left = sorted(index[depth].values())
        body.append(_branch(trie.trie(here, 1, left, 0), trie.trie(here, 0, left, 0)))
        if not last:
            body.append(_move(here, at[depth + 1]))
    body.append(_move(at[-1], answer))
    tokens.append(_cancel("".join(body)))
    return layout_fragments(tuple(tokens))


def shared_bounds(template: str) -> tuple[int, int]:
    """Exact worst steps and written bits of a shared template over all rows.

    Runs every row in lockstep with the interpreter's own transition.  The
    sources for zero and one inputs differ only at the slots, each run
    once, where a row takes its bit's command.  Rows whose state agrees
    merge, and a merged state keeps every undominated vector of
    per-component peaks: cursor, pointer, direction and the tape.  The
    dump adds a step and the printed flag's bit.
    """
    from esolangs.languages.retrograde.interpreter import _advance, _parse, _State

    zero, pairs, _ = _parse(template.replace(TEMPLATE_CHAR, PAIR[0]))
    one = _parse(template.replace(TEMPLATE_CHAR, PAIR[1]))[0]

    def bits(value: int) -> int:
        return (value.bit_length() or 1) + (value < 0)

    def parts(state: _State) -> _Peaks:
        cursor, pointer, direction, _, right = state
        return bits(cursor), bits(pointer), bits(direction), bits(right)

    start = tuple.__new__(_State, (0, 0, 1, 0, 0))
    front: dict[_State, set[_Peaks]] = {start: {parts(start)}}
    steps = worst = widest = 0
    while front:
        later: dict[_State, set[_Peaks]] = {}
        for state, peaks in front.items():
            if not 0 <= state.cursor < len(zero):
                worst = steps + 1
                widest = max(widest, 1 + max(map(sum, peaks)))
                continue
            c = state.cursor
            for code in (zero, one) if zero[c] != one[c] else (zero,):
                after = _advance(state, code, pairs)
                now = parts(after)
                merged = later.setdefault(after, set())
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
