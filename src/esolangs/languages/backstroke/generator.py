"""Backstroke template: input routers pick a row of permutation-coded blocks.

Input i is ``[(0) 1]`` for 0 and ``[1 (0)]`` for 1.  The page moves the
pointer with its instruction: "When the current instruction moves during a
permutation, the instruction pointer follows it."  Then comes "Moving to the
next instruction to the right."  So a 0, which moves nothing, runs the
instruction after it, and a 1, which moves itself over that instruction,
skips it: the one after runs.  A router that runs on a 0 moves the one
skipped on a 1 behind itself, so either way the pointer lands past both.
Every instruction permutes its neighbourhood, so its text length is fixed by
that length, whatever the table: each route is priced before any is written,
and the shortest ships, the earlier on ties.

Blocks (:func:`_blocks`, ``w`` the power of two in n/4..n/2, ``L = 2^w``): the
inputs split into ``H`` block bits, ``log2 w`` rotation bits ``c`` and ``w``
row bits ``J``.  The blocks stand first, then the ``H`` and ``c`` inputs, then
``L`` pairs of Fredkin bools, of ``D1`` and of ``D2``: ``[2 3 (0) 1]``, which
moves the answer two on and its carrier behind it, and ``[1 2 (0)]``, the next
answer and carrier, where the index has its top bit set, else ``[(0)]``; then
a spare ``[(0)]``, the ``J`` inputs and the answers ``0``, ``1`` and ``0``.
The block routers bring the half that holds the row's block next to them
(:func:`_halve`), and the last lifts it to the bools (:func:`_pick`).  The
``c`` routers rotate the bools' indices, the block permutes ``D1`` and ``D2``
and steps over them, and the ``J`` routers pick pair ``J`` as they do a block.
It is lifted to run on the answers ``0``, ``1``, ``0``, a carrier after each
of the first two, so the first left is bit ``c`` of ``a(J) ^ b(J)``.  A block
stores ``f`` on ``Z_2^w`` as ``b``, a bijection on ``D2``, and ``a = f ^ b``,
one on ``D1`` but for a row that takes the spare, 0 at every bit
(:func:`_split`).

Shared blocks (:func:`_blocks` with ``shared``, raced): blocks ``2v`` and
``2v + 1`` keep their own ``a`` and share one ``b``, found by an exact bounded
search (:func:`_shared_b`); D1 and the spare come first, then D2, and a fixed
instruction pairs them up after the block has run (:func:`_interleave`).  A
pair with no shared ``b`` found leaves the route out.

Sums (:func:`_summed`): the answers follow the routers by a weighted sum of
the inputs, 0 as ``[(0) 1]`` and 1 as ``[0 (1)]``, a carrier between each two;
a router drops its input's weight of them with their carriers, and after n
routers the first one left is the answer.  Few sums may decide the table, else
the sum is the row number.  Drops run on a 1 for a positive weight and on a 0
for a negative one; when the positive weights are more, every weight is
negated and the answers are read from the far end.

Shared subtables (:func:`_shared`): each subtable of the quasi-reduced
diagram keeps one router pair in its depth's block, and the router running
fetches its child's pair behind the next input.  The last routers move the
entry that is not the answer behind themselves.

The answer is the last entry before ``[1 (0)]``: every carrier, ``[2 (1) 0]``,
that the pointer reaches has the answer behind it and moves it past the entry
ahead, so the entries the routers leave stand behind it (2027-01-01).

An input the table ignores is followed by one nop, so it reads nothing, and
the table is projected onto the inputs it reads; a constant table is one
entry.

Every route ends ``[1 (0)]``, which swaps itself with the nop past the end,
so the pointer ends past it on every row and the answer is never the
bracketed instruction: else it ended on the answer after a router and on an
input or nop before it after an ignored input or a nop bool (2026-12-30).
The final dump ends ``<answer> [(0)] [1 (0)] [[(0)]]`` on every row.

Size:
    Blocks: one length per arity for every table reading all n inputs, O(T).
    Sums: 2 or 3 instructions per input, entries of 7 characters and carriers of 9.
    Shared: two routers of 2k + 2 or 2k + 3 indices per subtable above k.
    n=4 parity: 208 chars; n=10 random 1847: 2,467 chars.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from functools import reduce
from operator import or_

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import input_weights, signed_sum
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import balanced_token_width
from esolangs.languages.backstroke.descriptor import ONE, PAIR, ZERO

_SLOT: tuple[str | InputSlot, ...] = ("[", InputSlot(5, PAIR), "]")
_NOP = "[(0)]"
#: Fredkin bools: true in D1 moves the answer two on and its carrier behind
#: it, true in D2 the next answer and carrier; run on the answers 0, 1, 0,
#: each changes the first left.
_TRUE1, _TRUE2 = "[2 3 (0) 1]", "[1 2 (0)]"
#: [answer, self, entry] -> [entry, self, answer]: the pointer, past the
#: carrier, runs the answer, then the next carrier with it behind.
_CARRY = "[2 (1) 0]"
#: The last instruction: it swaps itself with the nop past the end.
_LAST = "[1 (0)]"
#: Cells a slot and its routers take: a halving router alone, the two
#: lifting routers, a rotating router alone, an ignored input's nop.
_CELLS = {"halve": 2, "lift": 3, "rot": 2, "ignored": 2}
#: The shared-b search: each of the fixed value orders (v ^ s for s in
#: 0..L-1) runs its own row-by-row backtrack to _ORDER_CAP nodes, then the
#: forward-checked backtrack runs to _NODE_CAP.  Both are exact; the caps
#: make it finish, and a pair left unsolved leaves the route out.  The
#: forward cap is held to the generation work: from n=12 to n=14 it grew
#: x7.6 at 200,000 (tests/generators/test_generation_work.py, random), where
#: 380 of random_tables(14)'s 384 pairs solve; the worst there takes 330,000.
#: At 5,000 the hardest pair the orders miss on random_tables(12) is left
#: unsolved (it takes 60,164), and every random_tables(14) table falls back.
_ORDER_CAP, _NODE_CAP = 3_000, 5_000
#: Rows the search is priced at: w = 4, n = 8..15.
_SEARCH_ROWS = 16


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


type _Unit = tuple[str | InputSlot | _Perm | _Blocks | _Shared, ...]


def _perm(mapping: Sequence[int]) -> _Perm:
    return _Perm(len(mapping), lambda: mapping)


def backstroke(truth_table: str) -> str:
    """Return a template whose last answer entry, before ``[1 (0)]``, is the row's."""
    return _layout(truth_table).source


def _units(truth_table: str) -> list[_Unit]:
    """Return the shortest route's instructions, the earlier on ties, then ``[1 (0)]``.

    The last instruction is the one the pointer must run: it swaps itself with
    the nop past the end, so the pointer ends past it on every row and never on
    the answer, which prints one way.
    """
    return [*_route(truth_table), (_LAST,)]


def _route(truth_table: str) -> list[_Unit]:
    """Return the shortest route's instructions, the earlier on ties."""
    n = len(truth_table).bit_length() - 1
    weights, table = input_weights(truth_table, n)
    routes: list[list[_Unit]] = [_summed(weights, table), _shared(truth_table)]
    # The rows of the blocks hold about T/2^w bits each: w follows log n.
    if (essential := sum(map(bool, weights))) >= 4:
        w = 1 << essential.bit_length() - 2
        blocks = _blocks(weights, table, w)
        assert blocks is not None, "unshared blocks always lay"
        routes.append(blocks)
        beat = min(map(_text_length, routes))
        if (paired := _paired_blocks(weights, table, w, beat)) is not None:
            routes.append(paired)
    return min(routes, key=_text_length)


def _paired_blocks(
    weights: Sequence[int], table: str, w: int, beat: int
) -> list[_Unit] | None:
    """Shared blocks, priced unsolved and searched only if shorter than ``beat``."""
    priced = _blocks(weights, table, w, shared=True)
    if priced is None or _text_length(priced) >= beat:
        return None
    data = [part for unit in priced for part in unit if isinstance(part, _Shared)]
    return priced if data and data[0].solve() is not None else None


def _text_length(units: list[_Unit]) -> int:
    """Characters of the one-line layout: the units and a space between each two."""
    return sum(sum(map(len, unit)) for unit in units) + len(units) - 1


def _ignored() -> list[_Unit]:
    # A 1 skips a nop: the input is read nowhere.
    return [_SLOT, (_NOP,)]


def _summed(weights: Sequence[int], table: str) -> list[_Unit]:
    """Drop a weight's entries per 1, of those that few sums or the rows need.

    A router moves the first entries behind itself, its input's weight of
    them and their carriers, so after n inputs the first entry left is the
    sum's, and the carriers take it past the rest.  A positive
    weight's router follows ``[1 (0)]``, which a 0 runs and a 1 skips; a
    negative weight's router follows the slot, so a 1 skips it.
    """
    used = [i for i, weight in enumerate(weights) if weight]
    if (signed := signed_sum(table, len(used))) is not None:
        by_input = dict(zip(used, signed.weights, strict=True))
        weights = [by_input.get(i, 0) for i in range(len(weights))]
        table = signed.outputs
    weights = list(weights)
    if sum(w > 0 for w in weights) > sum(w < 0 for w in weights):
        # Drops run on a 0: every weight negated, the answers read from the far end.
        total = sum(map(abs, weights))
        table = "".join(
            table[total - k] if 0 <= total - k < len(table) else "0"
            for k in range(max(total + 1, len(table)))
        )
        weights = [-w for w in weights]
    cells = [2 if weight <= 0 else 3 for weight in weights]
    units: list[_Unit] = []
    for i, weight in enumerate(weights):
        if not weight:
            units += _ignored()
            continue
        deeper = sum(cells[i + 1 :])
        drop = 2 * abs(weight)
        move: _Unit = (_Perm(1 + deeper + drop, _drop(deeper, drop)),)
        units += [_SLOT, ("[1 (0)]",), move] if weight > 0 else [_SLOT, move]
    for k, bit in enumerate(table):
        units += [(_CARRY,)] if k else []
        units.append((ONE if bit == "1" else ZERO,))
    return units


def _drop(deeper: int, drop: int) -> Callable[[], list[int]]:
    """[the first ``drop`` entries, self, the deeper instructions]."""
    return lambda: [*range(1 + deeper, 1 + deeper + drop), 0, *range(1, 1 + deeper)]


def _shared(truth_table: str) -> list[_Unit]:
    """The quasi-reduced diagram: a router pair per subtable, a level a block.

    The tape is x_0, the root's pair, then per depth d from 1 its
    subtables' pairs and x_d, then ``0`` and ``1``.  Reaching x_d, the
    node's pair follows it; a 0 runs the first, which moves the second
    behind it, and a 1 runs the second.
    The pair's router runs on [self, (other,) the next depth's pairs,
    x_(d+1)] and writes [(other,) the unused pairs, self, x_(d+1), the
    child's pair], so the pointer, following it, lands on x_(d+1) with
    everything else behind it.  The last routers move the ``0`` behind
    themselves for 1 and the ``1`` for 0, so the answer is left alone.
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
                    if bit:
                        units.append(("[1 (0) 2]" if child else "[2 (0) 1]",))
                    else:
                        units.append((_perm([1, 2, 0, 3] if child else [1, 3, 0, 2]),))
                else:
                    twin = not bit
                    fetch = _fetch(len(below), below[child], twin=twin)
                    units.append((_Perm(2 * len(below) + 2 + twin, fetch),))
        if d:
            units.append(_SLOT)
    return [*units, (ZERO,), (ONE,)]


def _fetch(count: int, c: int, *, twin: bool) -> Callable[[], list[int]]:
    """[(other,) the unused pairs, self, x_(d+1), pair c] over ``count`` pairs."""
    t = int(twin)

    def mapping() -> list[int]:
        others = [
            i for j in range(count) if j != c for i in (1 + t + 2 * j, 2 + t + 2 * j)
        ]
        return [*[1][:t], *others, 0, 2 * count + 1 + t, 1 + t + 2 * c, 2 + t + 2 * c]

    return mapping


def _lift(
    pool: int, picked: Sequence[int], gap: int, after: int, *, twin: bool
) -> _Perm:
    """[pool cells][gap][self][twin?][after] -> rest, gap, twin, self, after, picked."""
    own = pool + gap
    t = int(twin)

    def mapping() -> list[int]:
        rest = [i for i in range(pool) if i not in picked]
        return [
            *rest,
            *range(pool, own),
            *[own + 1][:t],
            own,
            *range(own + 1 + t, own + 1 + t + after),
            *picked,
        ]

    return _Perm(own + 1 + t + after, mapping, own)


def _halve(each: int, gap: int, half: int) -> list[_Unit]:
    """The router swapping the last two halves of ``half`` entries; a 1 skips it."""
    moved = each * half
    own = 2 * moved + gap

    def swap() -> list[int]:
        return [*range(moved, 2 * moved), *range(moved), *range(2 * moved, own), own]

    return [(_Perm(own + 1, swap, own),)]


def _pick(
    pool: int, zero: Sequence[int], one: Sequence[int], gap: int, after: int
) -> list[_Unit]:
    """Two lifting routers: ``zero``'s cells on a 0, ``one``'s on a 1.

    Each reaches back only to the first cell it lifts.  On a 1 the slot
    moves over the first router, which stays behind the second.
    """

    def arm(picked: Sequence[int], gap: int, *, twin: bool) -> _Perm:
        low = min(picked)
        return _lift(pool - low, [c - low for c in picked], gap, after, twin=twin)

    return [(arm(zero, gap, twin=True),), (arm(one, gap + 1, twin=False),)]


def _blocks(
    weights: Sequence[int], table: str, w: int, *, shared: bool = False
) -> list[_Unit] | None:
    """Lay the blocks, their routers, c's, the bools, J's routers and 0 C 1 C 0.

    With ``shared``, blocks stand in groups [A_2v, A_2v+1, B_v] (:class:`_Shared`),
    unsolved: ``None`` where there are no two blocks or the search is unpriced.
    """
    n = len(weights)
    used = [i for i, weight in enumerate(weights) if weight]
    k = w.bit_length() - 1
    rows, high = 1 << w, len(used) - w - k
    if shared and (high < 1 or rows > _SEARCH_ROWS):
        return None
    role = {u: j for j, u in enumerate(used)}
    first_j = used[high + k]

    def kind(i: int) -> str:
        j = role.get(i)
        if j is None:
            return "ignored"
        if j < high:
            return "lift" if j == high - 1 else "halve"
        if j < high + k:
            return "rot"
        return "lift" if j == len(used) - 1 else "halve"

    cells = [_CELLS[kind(i)] for i in range(n)]
    blocks = 1 << high
    pool = 3 * (blocks // 2) if shared else blocks
    data = (
        _Shared(table, w, high)
        if shared
        else _Blocks(table, w, high, len(_Perm(2 + 2 * rows, lambda: ())))
    )
    # The first instruction runs first: it steps over the blocks.
    units: list[_Unit] = [
        (_Perm(pool + 1, lambda: [*range(1, pool + 1), 0]),),
        (data,),
    ]
    for i in range(n):
        if i == first_j:
            trues = [q >> (w - 1) & 1 for q in range(rows)]
            if shared:
                units += [(_TRUE1 if true else _NOP,) for true in trues]
                units.append((_NOP,))  # the spare, after D1
                units += [(_TRUE2 if true else _NOP,) for true in trues]
            else:
                for true in trues:
                    units += [(_TRUE1 if true else _NOP,), (_TRUE2 if true else _NOP,)]
                units.append((_NOP,))
        j = role.get(i)
        if j is None:
            units += _ignored()
            continue
        if shared and i == first_j:
            # A fixed instruction interleaves D1' and D2' after the block ran.
            units.append((_interleave(rows),))
        units.append(_SLOT)
        if j < high:
            # Between the blocks and this router: the instruction that
            # stepped over them, the inputs since and this slot.
            gap = sum(cells[:i]) + 2
            after = sum(cells[i + 1 : first_j])
            if shared and j < high - 1:
                units += _halve(3, gap, blocks // 2 >> (j + 1))
            elif shared:
                units += _pick(3, [0, 2], [1, 2], gap, after)
            elif j < high - 1:
                units += _halve(1, gap, 1 << (high - 1 - j))
            else:
                units += _pick(2, [0], [1], gap, after)
        elif j < high + k:
            # Ahead lie the inputs before the bools and the lifted block.
            gap = sum(cells[i + 1 : first_j]) + 1 + shared
            units.append((_rotating(gap, 1 << (high + k - 1 - j), w, shared=shared),))
        else:
            # Between the pairs and this router: the spare and the block, or
            # the interleaver, the J inputs since and this slot.
            gap = 2 - shared + sum(cells[first_j:i]) + 1
            after = sum(cells[i + 1 :])
            if j < len(used) - 1:
                units += _halve(2, gap, 1 << (len(used) - 1 - j))
            else:
                units += _pick(4, [0, 1], [2, 3], gap, after)
    return [*units, (ZERO,), (_CARRY,), (ONE,), (_CARRY,), (ZERO,)]


def _interleave(rows: int) -> _Perm:
    """[D1' rows, unused, A, D2' rows, B, self] -> A, B, unused, pairs, self."""
    a, d2, b, own = rows + 1, rows + 2, 2 * rows + 2, 2 * rows + 3
    return _Perm(
        own + 1,
        lambda: [a, b, rows, *(i for q in range(rows) for i in (q, d2 + q)), own],
        own,
    )


def _rotating(gap: int, step: int, w: int, *, shared: bool) -> _Perm:
    """Keep ``gap`` cells; rotate the bools' indices by ``step``."""
    rows = 1 << w
    start = 1 + gap
    if shared:

        def split() -> list[int]:
            d1 = [start + _rotate(q, step, w) for q in range(rows)]
            d2 = [start + rows + 1 + _rotate(q, step, w) for q in range(rows)]
            return [0, *range(1, start), *d1, start + rows, *d2]

        return _Perm(start + 2 * rows + 1, split)

    def paired() -> list[int]:
        return [
            0,
            *range(1, start),
            *(start + 2 * _rotate(q, step, w) + d for q in range(rows) for d in (0, 1)),
        ]

    return _Perm(start + 2 * rows, paired)


def _rotate(q: int, step: int, w: int) -> int:
    """Rotate the ``w`` bits of an index left by ``step``."""
    return (q << step | q >> (w - step)) % (1 << w)


def _block_f(table: str, w: int, block: int) -> list[int]:
    """Block ``block``'s rows as ``w``-bit values, bit c from plane c."""
    rows = 1 << w
    f = [0] * rows
    for c in range(w):
        # A 0 rotates: c's zero bits put bit c under the top bit.
        base = (block * w + c) * rows
        for row in range(rows):
            f[row] |= int(table[base + row]) << c
    return f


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
        out = []
        for block in range(1 << self.high):
            a, b, unused = _split(_block_f(self.table, self.w, block))
            pairs = [
                2 * cell + d
                for ab in zip(a, b, strict=True)
                for d, cell in enumerate(ab, 1)
            ]
            out.append(_instruction([*pairs, 1 + 2 * unused, 0]))
        return " ".join(out)


class _Shared:
    """Groups [A_2v, A_2v+1, B_v]: A permutes D1 and the spare, B permutes D2.

    Blocks 2v and 2v+1 share ``b``; the block routers pick A_2v or A_2v+1
    and B_v.  Priced before any ``b`` is searched.
    """

    def __init__(self, table: str, w: int, high: int) -> None:
        self.table, self.w, self.high = table, w, high
        self._solved: list[tuple[list[int], list[int], list[int]]] | None = None
        self._tried = False

    def solve(self) -> list[tuple[list[int], list[int], list[int]]] | None:
        """Each pair's two D1 maps and shared ``b``, or ``None`` if a pair has none."""
        if not self._tried:
            self._tried = True
            rows = 1 << self.w
            out = []
            for v in range(1 << (self.high - 1)):
                f0 = _block_f(self.table, self.w, 2 * v)
                f1 = _block_f(self.table, self.w, 2 * v + 1)
                if (b := _shared_b(f0, f1)) is None:
                    return None
                out.append((_d1(f0, b, rows), _d1(f1, b, rows), b))
            self._solved = out
        return self._solved

    def __len__(self) -> int:
        rows = 1 << self.w
        groups = 1 << (self.high - 1)
        a = len(_Perm(rows + 3, lambda: ()))
        b = len(_Perm(rows + 1, lambda: ()))
        return groups * (2 * a + b) + 3 * groups - 1

    def text(self) -> str:
        rows = 1 << self.w
        out = []
        for a0, a1, b in self.solve() or ():
            for a in (a0, a1):
                unused = next(c for c in range(rows + 1) if c not in a)
                # [A, B, D1 cells 0..rows-1, spare] -> rows' cells, unused, A, B
                out.append(_instruction([*(2 + c for c in a), 2 + unused, 0, 1]))
            out.append(_instruction([*(1 + c for c in b), 0]))
        return " ".join(out)


def _d1(f: list[int], b: list[int], rows: int) -> list[int]:
    """D1's cell per row: ``f ^ b``; the second row wanting 0 takes the spare."""
    out, zero = [], False
    for x, y in zip(f, b, strict=True):
        a = x ^ y
        if a == 0:
            out.append(rows if zero else 0)
            zero = True
        else:
            out.append(a)
    return out


def _shared_b(f0: list[int], f1: list[int]) -> list[int] | None:
    """A bijection ``b`` with ``f0 ^ b`` and ``f1 ^ b`` each D1 maps, or ``None``.

    A D1 map takes each nonzero cell at most once and 0 at most twice (the
    spare).  The fixed value orders run first, then the forward-checked
    backtrack; each is exact, and capped, so the search always finishes.
    """
    for s in range(len(f0)):
        if (b := _ordered_b(f0, f1, s)) is not None:
            return b
    return _checked_b(f0, f1)


class _CappedError(Exception):
    """A search ran past its node cap."""


def _xor_tables() -> list[tuple[list[int], list[int]]]:
    """Per k < 16, a value mask's low and high bytes moved by ``v -> v ^ k``."""

    def moved(k: int, base: int) -> list[int]:
        return [
            sum(1 << (u + base ^ k) for u in range(8) if byte >> u & 1)
            for byte in range(256)
        ]

    return [(moved(k, 0), moved(k, 8)) for k in range(16)]


#: ``{v ^ k : v in m}`` is ``low[m & 255] | high[m >> 8]`` for ``low, high = _XOR[k]``.
_XOR = _xor_tables()


#: A D1 map's cells with room: bit c while cell c takes another row, and bit
#: 16 while the spare does, so that cell 0 takes two.
_SPARE = 1 << 16


def _take(room: int, cell: int) -> int:
    """``room`` after a row takes ``cell``: cell 0 takes the spare first."""
    return room & ~(1 << (cell or (16 if room & _SPARE else 0)))


def _options(
    f: tuple[list[int], list[int]], unused: int, room: tuple[int, int], free: int
) -> tuple[list[int], list[int]]:
    """The free rows, and each one's values: unused, both its cells with room."""
    (r0, r1), (f0, f1) = room, f
    x0 = [lo[r0 & 255] | hi[r0 >> 8 & 255] for lo, hi in _XOR]
    x1 = [lo[r1 & 255] | hi[r1 >> 8 & 255] for lo, hi in _XOR]
    rows = _bits(free)
    return rows, [x0[f0[r]] & x1[f1[r]] & unused for r in rows]


def _bits(mask: int) -> list[int]:
    """The set bits of a 16-value mask, lowest first."""
    return [v for v in range(16) if mask >> v & 1]


def _ordered_b(f0: list[int], f1: list[int], s: int) -> list[int] | None:
    """Backtrack: the row with fewest values next (lowest on ties), values as v ^ s.

    The state is masks: the values unused, each map's cells with room
    (:data:`_SPARE`) and the free rows.
    """
    f, every, b = (f0, f1), (1 << len(f0)) - 1, [-1] * len(f0)
    lo, hi = _XOR[s]
    nodes = 0

    def go(left: int, unused: int, r0: int, r1: int, free: int) -> bool:
        nonlocal nodes
        if not left:
            return True
        nodes += 1
        if nodes > _ORDER_CAP:
            raise _CappedError
        rows, opts = _options(f, unused, (r0, r1), free)
        sizes = [o.bit_count() for o in opts]
        if not (least := min(sizes)):
            return False
        row, moved = rows[sizes.index(least)], opts[sizes.index(least)]
        for v in [t ^ s for t in _bits(lo[moved & 255] | hi[moved >> 8])]:
            b[row] = v
            c0, c1 = _take(r0, f0[row] ^ v), _take(r1, f1[row] ^ v)
            if go(left - 1, unused ^ 1 << v, c0, c1, free ^ 1 << row):
                return True
        return False

    try:
        return b if go(len(f0), every, every | _SPARE, every | _SPARE, every) else None
    except _CappedError:
        return None


def _checked_b(f0: list[int], f1: list[int]) -> list[int] | None:
    """Forward-checked backtrack over row domains, value supports and cell slack.

    It branches on the row with fewest values or the value with fewest rows,
    whichever is fewer (lowest on ties), and fails a node when a row or value
    has no partner or the cells some row must still take exceed the slack.
    """
    f, every, b = (f0, f1), (1 << len(f0)) - 1, [-1] * len(f0)
    nodes = 0

    def go(left: int, unused: int, r0: int, r1: int, free: int) -> bool:
        nonlocal nodes
        if not left:
            return True
        nodes += 1
        if nodes > _NODE_CAP:
            raise _CappedError
        rows, dom = _options(f, unused, (r0, r1), free)
        sizes = [d.bit_count() for d in dom]
        if not min(sizes) or unused & ~_union(dom):
            return False
        # A map's cells hold one more row than are left (rows + 1 at first), so
        # cells no row reaches that hold two between them leave a row out.
        for fi, room in ((f0, r0), (f1, r1)):
            unreached = room & every & ~_reach(dom, [fi[r] for r in rows])
            if unreached.bit_count() + (unreached & 1 and room >> 16) > 1:
                return False
        pairs = list(zip(rows, dom, strict=True))
        takers = {v: [r for r, d in pairs if d >> v & 1] for v in _bits(unused)}
        vbest = min((len(rs), v) for v, rs in takers.items())[1]
        if len(takers[vbest]) < min(sizes):
            choices = [(r, vbest) for r in takers[vbest]]
        else:
            rbest = sizes.index(min(sizes))
            choices = [(rows[rbest], v) for v in _bits(dom[rbest])]
        for r, v in choices:
            b[r] = v
            c0, c1 = _take(r0, f0[r] ^ v), _take(r1, f1[r] ^ v)
            if go(left - 1, unused ^ 1 << v, c0, c1, free ^ 1 << r):
                return True
        return False

    try:
        return b if go(len(f0), every, every | _SPARE, every | _SPARE, every) else None
    except _CappedError:
        return None


def _union(masks: Iterable[int]) -> int:
    """The union of ``masks``."""
    return reduce(or_, masks, 0)


def _reach(masks: list[int], by: list[int]) -> int:
    """The union of ``{v ^ k : v in m}`` over the ``masks`` and their ``by``."""
    pairs = zip(map(_XOR.__getitem__, by), masks, strict=True)
    return _union(lo[m & 255] | hi[m >> 8] for (lo, hi), m in pairs)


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
        part.text() if isinstance(part, _Perm | _Blocks | _Shared) else part
        for part in unit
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
