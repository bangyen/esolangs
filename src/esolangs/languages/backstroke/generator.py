"""Backstroke template: input routers pick a row of permutation-coded blocks.

Input i is ``[(0) 1 2]`` for 0 and ``[(0) 2 1]`` for 1, which swaps the two
routers after it, so the first runs on 0 and the second on 1.  A router
runs on [self, twin, ...] and moves the twin behind itself, so the pointer,
following it, lands past the pair.  Every instruction permutes its
neighbourhood, so its text length is fixed by that length, whatever the
table: each route is priced before any is written, and the shortest ships,
the earlier on ties.

Blocks (:func:`_blocks`, ``w`` the power of two in n/4..n/2, ``L = 2^w``): the
inputs split into ``log2 w`` rotation bits ``c``, ``H`` block bits and ``w``
row bits ``J``.  After the blocks stand two regions of the page's Fredkin bools,
``D1`` (``2L`` cells) and ``D2`` (``L``): ``[(0) 1 3 2]`` and ``[(0) 2 1]``
where the low ``w`` index bits have the top bit set, else ``[(0)]``; then
the ``J`` inputs and the answers ``0`` and ``1``.  The ``c`` routers rotate
the regions' low index bits, the block routers bury every block but the
row's, whose one instruction permutes ``D1`` and ``D2`` and steps over them,
and the ``J`` routers XOR the index so cell 0 holds old cell ``J``.  The last
lifts both cell 0s to run on the answers; a true bool swaps them, so the first
left is bit ``c`` of ``a(J) ^ b(J)``.  A block stores ``f`` on ``Z_2^w`` as
``b``, a bijection on ``D2``, and ``a = g + L e`` on ``D1``, where ``g = f ^
b`` is at most 2-to-1 and ``e`` tells the two apart (:func:`_split`).

Sums (:func:`_summed`): the answers follow the routers by a weighted sum of
the inputs, 0 as ``[(0) 1]`` and 1 as ``[(0) 1 2]``; a 1 drops its input's
weight of them, and after n routers the first one left is the answer.  Few
sums may decide the table, else the sum is the row number.  A negative
weight's router has its arms swapped.

Shared subtables (:func:`_shared`): each subtable of the quasi-reduced
diagram keeps one router pair in its depth's block, and the router running
fetches its child's pair behind the next input.

An input the table ignores is followed by two nops, so it reads nothing,
and the table is projected onto the inputs it reads; a constant table is
one entry.

Size:
    Blocks: one length per arity for every table reading all n inputs, O(T).
    Sums: 3 instructions per input, entries of 7 or 9 characters.  Shared: two
    routers of 2k + 3 indices per subtable above k.
    n=4 parity: 193 chars; n=10 random 1847: 4,427 chars.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import input_weights, signed_sum
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import balanced_token_width
from esolangs.languages.backstroke.descriptor import ONE, PAIR, ZERO

_INPUT = InputSlot(3, PAIR)
_SLOT: tuple[str | InputSlot, ...] = ("[(0) ", _INPUT, "]")
_NOP = "[(0)]"
#: The page's Fredkin bools: true in D1 swaps the cells two and three on,
#: true in D2 the cells one and two on, so either swaps the answers.
_TRUE1, _TRUE2 = "[(0) 1 3 2]", "[(0) 2 1]"


def _digits(stop: int) -> int:
    """Sum decimal widths from zero through stop-1."""
    total = stop
    power = 10
    while power < stop:
        total += stop - power
        power *= 10
    return total


@dataclass(frozen=True)
class _Perm:
    """An instruction permuting ``size`` cells, itself the one at ``own``.

    It is written only if it ships.
    """

    size: int
    mapping: Callable[[], Sequence[int]]
    own: int = 0

    def __len__(self) -> int:
        # Brackets, the parentheses around its own index and a space between entries.
        return _digits(self.size) + self.size + 3

    def text(self) -> str:
        return _instruction(self.mapping(), self.own)


def _instruction(mapping: Sequence[int], own: int = 0) -> str:
    """Write ``mapping`` (initial index per final slot) with ``own`` marked."""
    return "[" + " ".join(f"({a})" if a == own else str(a) for a in mapping) + "]"


type _Unit = tuple[str | InputSlot | _Perm | _Blocks, ...]


def _perm(mapping: Sequence[int]) -> _Perm:
    return _Perm(len(mapping), lambda: mapping)


def backstroke(truth_table: str) -> str:
    """Return a template whose first trailing answer entry is the row's."""
    return _layout(truth_table).source


def _units(truth_table: str) -> list[_Unit]:
    """Return the shortest route's instructions, the earlier on ties."""
    n = len(truth_table).bit_length() - 1
    weights, table = input_weights(truth_table, n)
    routes = [_summed(weights, table), _shared(truth_table)]
    # The rows of the blocks hold about T/2^w bits each: w follows log n.
    if (essential := sum(map(bool, weights))) >= 4:
        routes.append(_blocks(weights, table, 1 << essential.bit_length() - 2))
    return min(routes, key=_text_length)


def _text_length(units: list[_Unit]) -> int:
    """Characters of the one-line layout: the units and a space between each two."""
    return sum(sum(map(len, unit)) for unit in units) + len(units) - 1


def _ignored() -> list[_Unit]:
    # A 1 swaps two nops: the input is read nowhere.
    return [_SLOT, (_NOP,), (_NOP,)]


def _summed(weights: Sequence[int], table: str) -> list[_Unit]:
    """Drop a weight's entries per 1, of those that few sums or the rows need.

    A router moves the first entries behind itself, its input's weight of
    them, so after n inputs the first entry left is the sum's; an ignored
    input is followed by two nops.  A negative weight drops at a 0, its
    routers swapped.
    """
    used = [i for i, weight in enumerate(weights) if weight]
    if (signed := signed_sum(table, len(used))) is not None:
        by_input = dict(zip(used, signed.weights, strict=True))
        weights = [by_input.get(i, 0) for i in range(len(weights))]
        table = signed.outputs
    units: list[_Unit] = []
    for i, weight in enumerate(weights):
        if not weight:
            units += _ignored()
            continue
        deeper = 3 * (len(weights) - 1 - i)
        drop = abs(weight)
        stay: _Unit = ("[1 (0)]",)
        move: _Unit = (_Perm(2 + deeper + drop, _drop(deeper, drop)),)
        units += [_SLOT, stay, move] if weight > 0 else [_SLOT, move, stay]
    units += [(ONE if bit == "1" else ZERO,) for bit in table]
    return units


def _drop(deeper: int, drop: int) -> Callable[[], list[int]]:
    """[other, the first ``drop`` entries, self, the deeper instructions]."""
    return lambda: [1, *range(2 + deeper, 2 + deeper + drop), 0, *range(2, 2 + deeper)]


def _shared(truth_table: str) -> list[_Unit]:
    """The quasi-reduced diagram: a router pair per subtable, a level a block.

    The tape is x_0, the root's pair, then per depth d from 1 its
    subtables' pairs and x_d, then ``0`` and ``1``.  Reaching x_d, the
    node's pair follows it.
    The pair's router runs on [self, other, the next depth's pairs, x_(d+1)]
    and writes [other, the unused pairs, self, x_(d+1), the child's pair],
    so the pointer, following it, lands on x_(d+1) with everything else
    behind it.  The last routers move the ``0`` behind themselves for 1.
    """
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    levels: list[dict[int, int]] = []
    for row in ids:
        first: dict[int, int] = {}
        for k, node in enumerate(row):
            first.setdefault(node, k)
        levels.append(first)
    units: list[_Unit] = [_SLOT]
    for d in range(n):
        below = {node: j for j, node in enumerate(levels[d + 1])}
        for chunk in levels[d].values():
            for bit in (0, 1):
                child = ids[d + 1][2 * chunk + bit]
                if d == n - 1:
                    units.append((_perm([1, 2, 0, 3] if child else [1, 0, 2, 3]),))
                else:
                    fetch = _fetch(len(below), below[child])
                    units.append((_Perm(2 * len(below) + 3, fetch),))
        if d:
            units.append(_SLOT)
    return [*units, (ZERO,), (ONE,)]


def _fetch(count: int, c: int) -> Callable[[], list[int]]:
    """[other, the unused pairs, self, x_(d+1), pair c] over ``count`` pairs."""

    def mapping() -> list[int]:
        others = [i for j in range(count) if j != c for i in (2 + 2 * j, 3 + 2 * j)]
        return [1, *others, 0, 2 * count + 2, 2 + 2 * c, 3 + 2 * c]

    return mapping


def _blocks(weights: Sequence[int], table: str, w: int) -> list[_Unit]:
    """Lay the c and block routers, the blocks, D1, D2, the J routers and 0 1."""
    n = len(weights)
    used = [i for i, weight in enumerate(weights) if weight]
    k = w.bit_length() - 1
    rows = 1 << w
    high = len(used) - w - k
    cells = 3 * rows
    role = {u: j for j, u in enumerate(used)}
    first_j = used[k + high]
    # The blocks and the regions sit just before the first J input's triple.
    before, blocks = 3 * first_j, 1 << high
    units: list[_Unit] = []
    for i in range(n):
        if i == first_j:
            block = _Perm(1 + cells, lambda: ())
            units.append((_Blocks(table, w, high, len(block)),))
            units += [(_TRUE1 if q >> (w - 1) & 1 else _NOP,) for q in range(rows)] * 2
            units += [(_TRUE2 if q >> (w - 1) & 1 else _NOP,) for q in range(rows)]
        j = role.get(i)
        if j is None:
            units += _ignored()
            continue
        here = 3 * (i + 1)
        if j < k:
            gap = before - here + blocks
            router = _rotating(gap, 1 << (k - 1 - j), w)
            units += [_SLOT, (router,), ("[1 (0)]",)]
        elif j < k + high:
            units += [_SLOT, *_halving(before - here, 1 << (high + k - j - 1))]
        # Since the regions: the block that ran, the inputs and this one's slot.
        elif j < len(used) - 1:
            router = _xoring(3 * (i - first_j) + 2, 1 << (len(used) - 1 - j), cells)
            units += [_SLOT, (router,), ("[1 (0)]",)]
        else:
            gap = 3 * (i - first_j) + 2
            units.append(_SLOT)
            # Ignored inputs may still follow.
            units += [(_last(gap, 3 * (n - 1 - i), bit, rows),) for bit in (1, 0)]
    return [*units, (ZERO,), (ONE,)]


def _rotating(gap: int, step: int, w: int) -> _Perm:
    """Move the twin behind; keep ``gap`` cells; rotate the regions' indices."""
    cells = 3 << w
    return _Perm(
        2 + gap + cells,
        lambda: [
            *(1, 0, *range(2, 2 + gap)),
            *(2 + gap + _rotate(q, step, w) for q in range(cells)),
        ],
    )


def _xoring(gap: int, bit: int, cells: int) -> _Perm:
    """XOR ``bit`` into the indices of the cells ``gap`` back; twin behind."""
    own = cells + gap
    return _Perm(
        own + 2,
        lambda: [*(q ^ bit for q in range(cells)), *range(cells, own), own + 1, own],
        own,
    )


def _rotate(q: int, step: int, w: int) -> int:
    """Rotate the low ``w`` bits of a cell index left by ``step``."""
    rows = 1 << w
    low = q % rows
    return (low << step | low >> (w - step)) % rows + q - low


def _halving(deeper: int, half: int) -> list[_Unit]:
    """Bury the high blocks on 0, the low ones on 1; keep ``deeper`` in place."""
    low, high = 2 + deeper, 2 + deeper + half

    def keep(kept: int, lost: int) -> Callable[[], list[int]]:
        return lambda: [
            1,
            *range(lost, lost + half),
            0,
            *range(2, 2 + deeper),
            *range(kept, kept + half),
        ]

    size = 2 + deeper + 2 * half
    return [(_Perm(size, keep(low, high)),), (_Perm(size, keep(high, low)),)]


def _last(gap: int, after: int, bit: int, rows: int) -> _Perm:
    """XOR ``bit``, then lift D1's and D2's cell 0 over ``after`` cells."""
    own = 3 * rows + gap

    def mapping() -> list[int]:
        cells = [q ^ bit for q in range(3 * rows)]
        second, first = cells.pop(2 * rows), cells.pop(0)
        behind = [*cells, *range(3 * rows, own), own + 1, own]
        return [*behind, *range(own + 2, own + 2 + after), first, second]

    return _Perm(own + 2 + after, mapping, own)


@dataclass(frozen=True)
class _Blocks:
    """The ``2^high`` blocks, priced before any is coded.

    A block permutes D1 by ``a`` and D2 by ``b`` at once: the regions are
    disjoint, so one instruction lists both, and then itself: it steps over them.
    """

    table: str
    w: int
    high: int
    each: int

    def __len__(self) -> int:
        return (self.each + 1 << self.high) - 1

    def text(self) -> str:
        w, high = self.w, self.high
        rows = 1 << w
        out = []
        for block in range(1 << high):
            # A 0 applies a stage: c's zero bits rotate by w - 1 - c in all,
            # putting bit c under the top bit; J's zero bits leave J ^ (L - 1).
            f = [0] * rows
            for c in range(1 << (w.bit_length() - 1)):
                base = ((c << high) | block) << w
                for row in range(rows):
                    if self.table[base | row] == "1":
                        f[row ^ (rows - 1)] |= 1 << c
            a, b = _coded(f, w)
            mapping = [*(1 + v for v in a), *(1 + 2 * rows + v for v in b), 0]
            out.append(_instruction(mapping))
        return " ".join(out)


def _coded(f: list[int], w: int) -> tuple[list[int], list[int]]:
    """Return D1's permutation, ``a`` then the unused cells, and ``b``."""
    rows = 1 << w
    b, g = _split(f, w)
    seen = bytearray(rows)
    taken = bytearray(2 * rows)
    a = []
    for x in range(rows):
        v = g[x] + rows * seen[g[x]]
        seen[g[x]] = 1
        taken[v] = 1
        a.append(v)
    return a + [q for q in range(2 * rows) if not taken[q]], b


def _split(f: list[int], w: int) -> tuple[list[int], list[int]]:
    """Return ``b`` a bijection and ``g = f ^ b`` at most 2-to-1, in O(L w).

    Bits are fixed top-down.  At bit t each row is an edge from its
    b-prefix class to its (g-prefix class, f's bit t) vertex, and an Euler
    orientation sets b's bit (0 leaves the b side): every vertex ends
    within one of balanced, so a b-class of s rows keeps at most
    ceil(s/2) and a g-class, two vertices, at most s/2 + 1.  From 2^w rows
    the b-classes end at one row and the g-classes at two.
    """
    rows = len(f)
    b, g = [0] * rows, [0] * rows
    for t in range(w - 1, -1, -1):
        ids: dict[tuple[int, int], int] = {}
        ends = []
        for x in range(rows):
            u = ids.setdefault((0, b[x]), len(ids))
            v = ids.setdefault((1, g[x] << 1 | f[x] >> t & 1), len(ids))
            ends.append((u, v))
        out = _orient(len(ids), ends)
        for x in range(rows):
            bit = 0 if out[x] else 1
            b[x] = b[x] << 1 | bit
            g[x] = g[x] << 1 | (bit ^ (f[x] >> t & 1))
    return b, g


def _orient(count: int, edges: list[tuple[int, int]]) -> list[bool]:
    """Orient edges (True: first end out) within one of balanced everywhere.

    Odd vertices pair up by dummy edges, so every degree is even and a
    walk that always leaves by an unused edge closes where it began.
    """
    degree = [0] * count
    for u, v in edges:
        degree[u] += 1
        degree[v] += 1
    odd = [x for x in range(count) if degree[x] & 1]
    walk = edges + list(zip(odd[::2], odd[1::2], strict=True))
    adjacent: list[list[int]] = [[] for _ in range(count)]
    for e, (u, v) in enumerate(walk):
        adjacent[u].append(e)
        adjacent[v].append(e)
    used = bytearray(len(walk))
    out = [False] * len(walk)
    at = [0] * count
    for x in range(count):
        here = adjacent[x]
        while True:
            while at[x] < len(here) and used[here[at[x]]]:
                at[x] += 1
            if at[x] == len(here):
                break
            # Walk a closed trail from x, orienting each edge as crossed.
            y = x
            while True:
                there = adjacent[y]
                while at[y] < len(there) and used[there[at[y]]]:
                    at[y] += 1
                if at[y] == len(there):
                    break
                e = there[at[y]]
                used[e] = 1
                u, v = walk[e]
                out[e] = u == y
                y = v if u == y else u
    return out[: len(edges)]


def _render(unit: _Unit) -> tuple[str | InputSlot, ...]:
    return tuple(
        part.text() if isinstance(part, _Perm | _Blocks) else part for part in unit
    )


def _layout(truth_table: str, width: int = 0) -> TemplateLayout:
    """Space-separate the instructions; with ``width``, wrap lines at spaces.

    A wrapped layout may break inside an instruction: the interpreter
    splits a body on any whitespace, and B_0 alone is about T/2 indices.
    """
    parts: list[str | InputSlot] = []
    line = 0
    units = _atoms(truth_table) if width else [_render(u) for u in _units(truth_table)]
    for unit in units:
        size = sum(len(u) for u in unit)
        if line:
            gap = "\n" if width and line + 1 + size > width else " "
            parts.append(gap)
            line = 0 if gap == "\n" else line + 1
        parts += unit
        line += size
    return layout_fragments(tuple(parts))


def _atoms(truth_table: str) -> list[tuple[str | InputSlot, ...]]:
    """The instructions split at their inner spaces; a slot's stays whole."""
    atoms: list[tuple[str | InputSlot, ...]] = []
    for unit in map(_render, _units(truth_table)):
        if len(unit) == 1 and isinstance(unit[0], str):
            atoms += [(word,) for word in unit[0].split(" ")]
        else:
            atoms.append(unit)
    return atoms


def backstroke_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)


def backstroke_balance_request(request: BalanceRequest) -> TemplateLayout:
    """The squarest layout: one closed-form line width over the words."""
    request.template_source()  # balancing contract: plain text raises TypeError
    sizes = ["x" * sum(map(len, unit)) for unit in _atoms(request.table)]
    return _layout(request.table, balanced_token_width(sizes, " "))
