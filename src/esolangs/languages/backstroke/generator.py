"""Backstroke template: input routers pick a row of permutation-coded blocks.

Input i is ``[(0) 1 2]`` for 0 and ``[(0) 2 1]`` for 1, which swaps the two
routers after it, so the first runs on 0 and the second on 1.  A router
runs on [self, twin, ...] and moves the twin behind itself, so the pointer,
following it, lands past the pair.  Every instruction permutes its
neighbourhood, so its text length is fixed by that length, whatever the
table: each route is priced before any is written, and the shortest ships,
the earlier on ties.

Blocks (:func:`_blocks`, ``w`` the power of two in n/4..n/2, ``L = 2^w``): the
inputs split into ``H`` block bits, ``log2 w`` rotation bits ``c`` and ``w`` row
bits ``J``.  The blocks stand first, then the ``H`` and ``c`` inputs, then ``L``
pairs of the page's Fredkin bools, of ``D1`` and of ``D2``: ``[(0) 1 3 2]`` and
``[(0) 2 1]`` where the index has its top bit set, else ``[(0)]``; then a spare
``[(0)]``, the ``J`` inputs and the answers ``0`` and ``1``.  The block routers
bring the half that holds the row's block next to them, and the last lifts it to
the bools (:func:`_nearing`).  The ``c`` routers rotate the bools' indices, the block
permutes ``D1`` and ``D2`` and steps over them, and the ``J`` routers pick pair
``J`` as they do a block.  It is lifted to run on the answers; a true bool swaps
them, so the first left is bit ``c`` of ``a(J) ^ b(J)``.  A block stores ``f`` on
``Z_2^w`` as ``b``, a bijection on ``D2``, and ``a = f ^ b``, one on ``D1`` but for a
row that takes the spare, 0 at every bit (:func:`_split`).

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
    n=4 parity: 193 chars; n=10 random 1847: 2,799 chars.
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
    """Lay the blocks, their routers, c's, the bools, J's routers and 0 1."""
    n = len(weights)
    used = [i for i, weight in enumerate(weights) if weight]
    k = w.bit_length() - 1
    rows, high = 1 << w, len(used) - w - k
    role = {u: j for j, u in enumerate(used)}
    first_j = used[high + k]
    blocks = 1 << high
    block = _Perm(2 + 2 * rows, lambda: ())
    # The first instruction runs first: it steps over the blocks.
    units: list[_Unit] = [
        (_Perm(blocks + 1, lambda: [*range(1, blocks + 1), 0]),),
        (_Blocks(table, w, high, len(block)),),
    ]
    for i in range(n):
        if i == first_j:
            for q in range(rows):
                true = q >> (w - 1) & 1
                units += [(_TRUE1 if true else _NOP,), (_TRUE2 if true else _NOP,)]
            units.append((_NOP,))
        j = role.get(i)
        if j is None:
            units += _ignored()
            continue
        units.append(_SLOT)
        # Between the blocks, or the pairs, and this router: the spare, the
        # instruction that stepped over them, the inputs since and this slot.
        if j < high:
            gap, after = 3 * i + 2, 3 * (first_j - 1 - i)
            units += _nearing(1, gap, after, 1 << (high - 1 - j))
        elif j < high + k:
            # Ahead lie the inputs before the bools and the lifted block.
            gap = 3 * (first_j - 1 - i) + 1
            units += [(_rotating(gap, 1 << (high + k - 1 - j), w),), ("[1 (0)]",)]
        else:
            gap, after = 3 * (i - first_j) + 3, 3 * (n - 1 - i)
            units += _nearing(2, gap, after, 1 << (len(used) - 1 - j))
    return [*units, (ZERO,), (ONE,)]


def _rotating(gap: int, step: int, w: int) -> _Perm:
    """Move the twin behind; keep ``gap`` cells; rotate the bools' indices."""
    rows = 1 << w
    start = 2 + gap
    return _Perm(
        start + 2 * rows,
        lambda: [
            *(1, 0, *range(2, start)),
            *(start + 2 * _rotate(q, step, w) + d for q in range(rows) for d in (0, 1)),
        ],
    )


def _nearing(each: int, gap: int, after: int, half: int) -> list[_Unit]:
    """Bring the half of the entries that the input picks next to the ``gap``.

    An entry is ``each`` cells and the last ``2 half`` entries are left to pick
    from; a 1 finds the later half there already.  The last input lifts its
    entry over the ``after`` cells ahead instead.
    """
    if half > 1:
        moved = each * half
        own = 2 * moved + gap

        def swap() -> list[int]:
            halves = [*range(moved, 2 * moved), *range(moved)]
            return [*halves, *range(2 * moved, own), own + 1, own]

        return [(_Perm(own + 2, swap, own),), ("[1 (0)]",)]

    def lift(entries: int) -> _Perm:
        own = entries * each + gap

        def mapping() -> list[int]:
            behind = [*range(each, own), own + 1, own]
            return [*behind, *range(own + 2, own + 2 + after), *range(each)]

        return _Perm(own + 2 + after, mapping, own)

    return [(lift(2),), (lift(1),)]


def _rotate(q: int, step: int, w: int) -> int:
    """Rotate the ``w`` bits of an index left by ``step``."""
    return (q << step | q >> (w - step)) % (1 << w)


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
        rows, planes = 1 << self.w, self.w
        out = []
        for block in range(1 << self.high):
            f = [0] * rows
            for c in range(planes):
                # A 0 rotates: c's zero bits put bit c under the top bit.
                base = (block * planes + c) * rows
                for row in range(rows):
                    f[row] |= int(self.table[base + row]) << c
            a, b, unused = _split(f)
            pairs = [
                2 * cell + d
                for ab in zip(a, b, strict=True)
                for d, cell in enumerate(ab, 1)
            ]
            out.append(_instruction([*pairs, 1 + 2 * unused, 0]))
        return " ".join(out)


def _split(f: list[int]) -> tuple[list[int], list[int], int]:
    """Return D1's cell and D2's of each row, and D1's cell that none takes.

    Two bijections of ``Z_2^w`` XOR to any ``f`` that itself XORs to 0 (Hall
    1952), so the last row's ``f`` is changed to make it so.  A row takes a free
    ``b``; if ``a = f ^ b`` is another row's, that row is moved to the other free
    ``b``, and so on: no state has two predecessors and the first has none, so
    it ends.  The last row is left with a pair that fits.  XORing both by one
    number then makes its true ``a`` 0, the spare's.
    """
    rows = len(f)
    b = [0] * rows
    owner: list[int | None] = [None] * rows
    free = list(range(rows))
    for start in range(rows - 1):
        row, cell, other = start, free.pop(), free.pop()
        while True:
            a = cell ^ f[row]
            moved, owner[a] = owner[a], row
            b[row], cell = cell, b[row]
            if moved is None:
                break
            row, cell, other = moved, other, b[moved]
        free.append(other)
    last = rows - 1
    b[last] = free.pop()
    shift = b[last] ^ f[last]
    b = [cell ^ shift for cell in b]
    first = [cell ^ value for cell, value in zip(b, f, strict=True)]
    unused = next(cell for cell in range(rows) if cell not in first[:last])
    return [*first[:last], rows], b, unused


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
