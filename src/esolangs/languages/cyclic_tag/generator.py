"""Cyclic tag Boolean program generator: a summed gap chain, or blocks and a lane.

Termination answers: 0 = the queue runs dry, 1 = the run repeats a state.
Each step deletes the queue's first bit and, if it was 1, appends the current
production; the pointer advances either way.  The queue is the inputs, then a
marker:

- Production i belongs to input i: a 1 appends one ``0`` per unit of the
  input's weight, so the queue gains ``row`` zeros.
- The marker meets production n, ``1``, re-appends itself, then meets its
  row's production alone: empty for a 0, so the queue runs dry; for a 1,
  ``0^(g-1) 1`` with g the distance to the next 1 row, cyclically, so the lone
  1 hops from 1 row to 1 row and the (pointer, queue) state repeats each lap.

``0110`` is ``0;0;1;;000001;,$$1``.  A constant 0 is one empty production
and the inputs; a constant 1 is the production ``1``, whose queue keeps its 1s.

Weights that take fewer sums than rows race the row's, with and without
negative ones: the productions are a cycle, so ``-w`` is the period less w.
:func:`_modular_blocks` races them: the a high inputs pick one of D = 2^a
blocks, the low ones delay its read by Z, and a fire every B phases meets
block Y's payload bit (c - Y - Z) mod B, which holds row Z; no block pads.
A payload ends one 0 after its last 1, and an all-zero block is empty where
the marker's zeros pass it.  The split, a lag under three and the residue c
are a fixed list.  Fire t appends ``0^X_t 1``, X_t the least that lands every
row it fires past P1, the last phase reading a payload 1; from there a lane
of ``1`` productions and a bridge ``0^(P1+1) 1`` carry the lone 1 round for
ever.  The pointer passes one production a row, so none folds a constant or
repeated span.

Size:
    3T + 3n + 3 chars at most by the row.  Blocks take O(T) chars, D near
    sqrt(T), and decide in O(sqrt T) steps; n=10 random 1847: 1,583 chars.
    Symmetric tables count set bits: n=8 parity: 54 chars,
    n=8 and: 54 chars, n=16 and: 102 chars.
"""

from collections.abc import Iterable, Iterator, Sequence
from functools import partial

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    layout_fragments,
)
from esolangs.languages.cyclic_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
#: Race blocks read modulo B (no pads) with the routes above.
_MODULAR = True
#: The least positive weights, their lowest sum 0 and the answers by sum.
_shared_sum = partial(signed_sum, negative=False)


def cyclic_tag(truth_table: str) -> str:
    """Return an ordered queue embed answering by halt (0) or a repeat (1)."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # One production ``1``: the 0s die, the 1s persist and the queue repeats.
        rule = "1" if bit == "1" else ""
        return layout_fragments((rule + ",", *(_INPUT,) * n, rule))
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    drawn = [_summed(n, used, [1 << i for i in range(len(used))][::-1], 0, table)]
    if (shared := _shared_sum(table, len(used))) is not None:
        drawn.append(_summed(n, used, *shared))
    if (signed := signed_sum(table, len(used))) is not None:
        weights, low, answers = signed
        drawn.append(_summed(n, used, weights, low, answers))
    if _MODULAR and (modular := _modular_blocks(n, used, table)) is not None:
        drawn.append(modular)
    return min(drawn, key=lambda layout: len(layout.source))


def _summed(
    n: int, used: Sequence[int], weights: Sequence[int], low: int, table: str
) -> TemplateLayout:
    """Append each input's weight in zeros, then meet the sum's production.

    The marker's own production makes up for a ``low`` below 0.  A 1 sum's
    production hops the lone 1 to the next 1 sum, the last round the cycle.
    """
    period = n + 1 + len(table)
    # An ignored input's rule is empty: its symbol is deleted unread.
    zeros = dict(zip(used, weights, strict=True))
    rules = ["0" * (zeros.get(i, 0) % period) for i in range(n)]
    rules.append("0" * -low + "1")
    ones = [j for j, answer in enumerate(table) if answer == "1"]
    gaps = {j: (ones[(k + 1) % len(ones)] - j - 1) % period for k, j in enumerate(ones)}
    rules.extend("0" * gaps[j] + "1" if j in gaps else "" for j in range(len(table)))
    return _written(rules, [*[_INPUT] * n, "1"])


def _modular_blocks(n: int, used: list[int], table: str) -> TemplateLayout | None:
    """Return the shortest modular blocks over a fixed list; ``None`` under two inputs.

    The a high inputs pick block Y of D = 2^a, the low ones delay its payload
    by Z, and a ``1`` every B phases meets only the payload bit at (c - Y - Z)
    mod B, which holds row Z.  The split, the lag and the residue c are raced
    in that order; the first shortest wins.  Lag 0 traces no early row, so
    every split has a plan.
    """
    m = len(used)
    if m < 2:
        return None
    best: tuple[int, ...] | None = None
    shape: _Shape | None = None
    for a in sorted({(m - 1) // 2, m // 2, (m + 1) // 2} - {0, m}):
        candidate = _Shape(n, a, m - a, table)
        # Ties keep the earlier split, then the least (lag, c).
        bound = None if best is None else best[0]
        if (found := candidate.cheapest(bound)) is not None:
            best, shape = found, candidate
    assert best is not None
    assert shape is not None
    _, lag, c, _ = best
    return _written(*_modular(shape, used, lag, c))


def _lags(d: int) -> range:
    """Return the marker's lags to race, each below D: its zeros pass the blocks."""
    return range(min(d, 3))


class _Shape:
    """One split of the blocks; plans are priced from each block's 1s.

    Block Y's payload bit i is read at phase s0 + Y + Z + i, s0 = n + 1 + D -
    lag, and the fires sit at phases f = s0 + c (mod B).  Payload index i holds
    row (c - Y - i) mod B, cut one 0 after its last 1; an all-zero block is
    empty where the marker's D - 1 - lag zeros pass it.
    """

    def __init__(self, n: int, a: int, b: int, table: str) -> None:
        self.n, self.a, self.d, self.w, self.table = n, a, 1 << a, 1 << b, table
        w = self.w
        self.blocks = [table[y * w : (y + 1) * w] for y in range(self.d)]
        self.tops = [block.rfind("1") for block in self.blocks]
        # ones[y][j]: block Y's first row at or after j, cyclically, holding a 1.
        self.ones = [_cyclic_next(block) for block in self.blocks]

    def last_one(self, y: int, c: int) -> int:
        """Return the last payload index holding a 1, -1 for none."""
        r = (c - y) % self.w
        j = self.ones[y][(r + 1) % self.w]
        return -1 if j < 0 else (r - j) % self.w

    def payload(self, y: int, c: int, lag: int) -> str:
        """Return block Y's production."""
        block, r = self.blocks[y], (c - y) % self.w
        bits = block[r::-1] + block[:r:-1]
        k = self.last_one(y, c)
        size = 0 if k < 0 and self.d - 1 - lag >= 1 else k + 2
        return (bits + "0")[:size]

    def cheapest(self, bound: int | None) -> tuple[int, ...] | None:
        """Return the least (chars, lag, c, last phase reading a 1).

        Only one under ``bound`` chars, if given; ``None`` if none is.
        """
        best: tuple[int, ...] | None = None
        for c in range(self.w):
            for plan in self._plans(c):
                # Tracing only lengthens a plan, so its lower bound prunes.
                if bound is not None and plan[0] >= bound:
                    continue
                if best is not None and plan[:3] >= best[:3]:
                    continue
                if (traced := self._traced(plan)) is None:
                    continue
                if bound is not None and traced[0] >= bound:
                    continue
                if best is None or traced[:3] < best[:3]:
                    best = traced
        return best

    def _plans(self, c: int) -> Iterator[tuple[int, ...]]:
        """Yield each lag's (chars, lag, c, last) before the early rows.

        Rows from Y + Z = lag on read their whole payload in the run, and the
        row's bit is the only one on a fire (index B is a 0).  A 1 there
        appends a 1, read after the block and on a fire once more; else the
        block's final 0, or for an empty block the marker's last zero, is the
        last deleted.  The early rows can only raise the last phase, so the
        chars are a lower bound until :meth:`_traced`.
        """
        n, d, w = self.n, self.d, self.w
        marks = [self.last_one(y, c) for y in range(d)]
        empty = marks.count(-1)
        total = sum(marks) + empty + (d - empty) * 2
        # From row y0 on: the latest payload 1 (y + k) and appended 1 (p1 - s0).
        reach, fired = [-1] * (d + 1), [-1] * (d + 1)
        for y in range(d - 1, -1, -1):
            k, top = marks[y], self.tops[y]
            reach[y] = max(reach[y + 1], y + k if k >= 0 else -1)
            ones = -1
            if top >= 0:
                ones = y + top + k + 2
                ones += (ones - c) % w == 0
            fired[y] = max(fired[y + 1], ones)
        start = n + 1 + d
        for lag in _lags(d):
            s0 = start - lag
            y0 = max(0, lag - w + 1)
            last = max(start, s0 + w - 1 + reach[y0] if reach[y0] >= 0 else start)
            ones = fired[min(lag, d)]
            for y in range(y0, min(lag, d)):
                top, k = self.tops[y], marks[y]
                if top >= lag - y:
                    p1 = y + top + k + 2
                    ones = max(ones, p1 + ((p1 - c) % w == 0))
            if ones >= 0:
                last = max(last, s0 + ones)
            size = total + (empty if d - 1 - lag < 1 else 0)
            fixed = 2 * d + w - lag + size + n
            yield fixed + _fires(start, last, s0 + c, w) + last, lag, c, last

    def _traced(self, plan: tuple[int, ...]) -> tuple[int, ...] | None:
        """Return the plan with its early rows traced; ``None`` if one is wrong.

        The rows below the lag meet blocks' productions first (:func:`_early`);
        a row is right when exactly its 1 rows meet one fire.
        """
        chars, lag, c, last = plan
        if not lag:
            return plan
        n, d, w = self.n, self.d, self.w
        f = n + 1 + d - lag + c
        productions = _Productions(self, c, lag)
        for y in range(min(lag, d)):
            for z in range(min(lag - y, w)):
                run = _early_run(productions, f, (y, z), lag)
                if run is None or (run[0] >= 0) != (self.table[y * w + z] == "1"):
                    return None
                last = max(last, _early(productions, f, (y, z), lag))
        chars += _fires(n + 1 + d, last, f, w) - _fires(n + 1 + d, plan[3], f, w)
        return chars + last - plan[3], lag, c, last


class _Productions:
    """Block productions of one plan, built when the early rows' trace meets them."""

    def __init__(self, shape: _Shape, c: int, lag: int) -> None:
        self.shape, self.c, self.lag = shape, c, lag
        self.built: dict[int, str] = {}

    def __getitem__(self, y: int) -> str:
        if y not in self.built:
            self.built[y] = self.shape.payload(y, self.c, self.lag)
        return self.built[y]


def _cyclic_next(block: str) -> list[int]:
    """Return each row j's first row at or after it holding a 1, cyclically."""
    out = [-1] * len(block)
    following = block.find("1")
    for j in range(len(block) - 1, -1, -1):
        if block[j] == "1":
            following = j
        out[j] = following
    return out


def _fires(start: int, last: int, f: int, w: int) -> int:
    """Return the fires in phases start..last: those congruent to f modulo B."""
    first = start + (f - start) % w
    return 0 if first > last else (last - first) // w + 1


def _pre_start(
    productions: _Productions, at: tuple[int, int], lag: int
) -> tuple[int, str, int]:
    """Step row Z of block Y to the first fire phase; return phase, queue, last 1.

    Its first lag - Y - Z phases meet blocks' productions: a 1 read at phase p
    appends block p - n - 1, and a payload shorter than those phases lets the
    appended blocks' own bits meet them too, so these few phases are stepped.
    """
    shape = productions.shape
    n, d = shape.n, shape.d
    y, z = at
    start = n + 1 + d
    phase, last = start - (lag - y - z), -1
    queue = productions[y]
    while queue and phase < start:
        bit, queue = queue[0], queue[1:]
        if bit == "1":
            last = phase
            queue += productions[phase - n - 1]
        phase += 1
    return phase, queue, last


def _early(productions: _Productions, f: int, at: tuple[int, int], lag: int) -> int:
    """Return the last phase an early row reads a 1 when a fire appends ``1``.

    This prices the plan: the appended 1 is read last, on a fire once more.
    """
    w = productions.shape.w
    phase, queue, last = _pre_start(productions, at, lag)
    if not queue:
        return last
    if (top := queue.rfind("1")) >= 0:
        last = max(last, phase + top)
    fires = queue[(f - phase) % w :: w].count("1")
    phase += len(queue)
    while fires:
        last = phase
        fires -= (phase - f) % w != 0
        phase += 1
    return last


def _early_run(
    productions: _Productions, f: int, at: tuple[int, int], lag: int
) -> tuple[int, int, int] | None:
    """Return an early row's fire phase (-1 for none), end phase and last 1 read.

    ``None`` if two of its bits meet fires.
    """
    w = productions.shape.w
    phase, queue, _ = _pre_start(productions, at, lag)
    hits = [phase + i for i in range((f - phase) % w, len(queue), w) if queue[i] == "1"]
    if len(hits) > 1:
        return None
    top = queue.rfind("1")
    return (
        (hits[0] if hits else -1),
        phase + len(queue),
        phase + top if top >= 0 else -1,
    )


def _modular(
    shape: _Shape, used: list[int], lag: int, c: int
) -> tuple[list[str], list[str | InputSlot]]:
    """Return the productions and queue of the blocks read modulo B.

    The marker's rule appends its copy and D - 1 - lag zeros, so payloads pass
    the blocks.  Row (Y, Z) from Y + Z = lag on reads its payload from phase
    s0 + Y + Z; a 1 row meets one fire and nothing else is in the queue, so the
    fire's ``0^X 1`` lands its 1 alone at the payload's end plus X.
    """
    n, a, d, w = shape.n, shape.a, shape.d, shape.w
    m = len(used)
    rank = {i: k for k, i in enumerate(used)}
    rules: list[str] = []
    queue: list[str | InputSlot] = []
    for i in range(n):
        k = rank.get(i)
        # An ignored input's rule is empty: its symbol is deleted unread.
        rules.append(
            "" if k is None else "0" * (1 << (a - 1 - k if k < a else m - 1 - k))
        )
        queue.append(_INPUT)
        if k == a - 1:
            rules.append("1" + "0" * (d - 1 - lag))
            queue.append("1")
    payloads = [shape.payload(y, c, lag) for y in range(d)]
    rules.extend(payloads)
    start = n + 1 + d
    s0, f = start - lag, start - lag + c
    # P1, the last phase reading a payload 1, and each fire's earliest end.
    p1, ends = start - 1, dict[int, int]()
    for y, payload in enumerate(payloads):
        if (top := payload.rfind("1")) >= 0 and w - 1 >= lag - y:
            p1 = max(p1, s0 + y + w - 1 + top)
        for z in range(max(0, lag - y), w):
            if shape.table[y * w + z] == "1":
                fire = s0 + y + z + (c - y - z) % w
                end = s0 + y + z + len(payload)
                ends[fire] = min(ends.get(fire, end), end)
    productions = _Productions(shape, c, lag)
    early = [(y, z) for y in range(min(lag, d)) for z in range(min(lag - y, w))]
    for at in early:
        run = _early_run(productions, f, at, lag)
        assert run is not None
        fire, end, top = run
        p1 = max(p1, top)
        if fire >= 0:
            ends[fire] = min(ends.get(fire, end), end)
    assert ends
    zeros = {fire: max(0, p1 + 1 - end) for fire, end in ends.items()}
    lane = p1 + 1
    # The latest landing: a fire's latest end plus its zeros.
    hi = lane
    for y, payload in enumerate(payloads):
        for z in range(max(0, lag - y), w):
            if shape.table[y * w + z] == "1":
                fire = s0 + y + z + (c - y - z) % w
                hi = max(hi, s0 + y + z + len(payload) + zeros[fire])
    for at in early:
        fire, end, _ = _early_run(productions, f, at, lag) or (-1, 0, 0)
        if fire >= 0:
            hi = max(hi, end + zeros[fire])
    for p in range(start, hi + 1):
        if p in zeros:
            rules.append("0" * zeros[p] + "1")
        elif p < lane:
            rules.append("")
        elif p < hi:
            rules.append("1")
        else:
            rules.append("0" * lane + "1")
    return rules, queue


def _written(rules: Iterable[str], queue: Iterable[str | InputSlot]) -> TemplateLayout:
    return layout_fragments((";".join(rules) + ",", *queue))


def cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
