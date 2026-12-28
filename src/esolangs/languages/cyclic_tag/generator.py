"""Cyclic tag Boolean program generator: a padded sum, or a block and phase.

Each step deletes the queue's first bit and, if it was 1, appends the
current production; the production pointer advances either way.  The base
counts the row in zeros.  The queue is the inputs, then a marker:

- Production i belongs to input i: a 1 appends one ``0`` per unit of the
  input's weight, so the queue gains ``row`` zeros.
- The marker meets production n, ``1``, re-appends itself, then meets its
  row's production: empty for a 1 (the marker is the last bit deleted),
  ``0`` for a 0 (the appended 0 is).  The queue then runs dry.

``0110`` on row 2 is ``00;0;1;0;;;0,101``.  A constant table is one empty
production: the inputs are deleted unread, then the literal answer.

Weights that take fewer sums than rows race the row's, with and without
negative ones: the productions are a cycle, so ``-w`` is the period less w.
:func:`_modular_blocks` races them: the a high inputs pick one of D = 2^a
blocks, the low ones delay its read by Z, and a ``1`` every B phases meets
block Y's payload bit (c - Y - Z) mod B, which holds row Z; no block pads.
The split, a lag and the residue c are a fixed list.  The pointer
passes one production a row, so none folds a constant or repeated span.

Size:
    3T + 2n + 1 chars at most by the row.  Blocks take at most
    T + 6D + 6B + 2n + 20 chars, D near sqrt(T), in at most
    n + 2D + 3B + 14 steps; n=10 random 1847: 1,277 chars.
    Symmetric tables count set bits: n=8 parity: 41 chars,
    n=8 and: 44 chars, n=16 and: 84 chars.
"""

from collections.abc import Iterable, Sequence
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
    """Return an ordered queue embed with final-deletion output."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments((",", *(_INPUT,) * n, bit))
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

    The marker's own production makes up for a ``low`` below 0.
    """
    period = n + 1 + len(table)
    # An ignored input's rule is empty: its symbol is deleted unread.
    zeros = dict(zip(used, weights, strict=True))
    rules = ["0" * (zeros.get(i, 0) % period) for i in range(n)]
    rules.append("0" * -low + "1")
    rules.extend("" if answer == "1" else "0" for answer in table)
    return _written(rules, [*[_INPUT] * n, "1"])


def _modular_blocks(n: int, used: list[int], table: str) -> TemplateLayout | None:
    """Return the shortest modular blocks over a fixed list; ``None`` under two inputs.

    Bitwise Cyclic Tag's construction: the a high inputs pick block Y of D =
    2^a, the low ones delay its payload by Z, and a ``1`` every B phases meets
    only the payload bit at (c - Y - Z) mod B, which holds row Z.  The split,
    the lag and the residue c are raced in a fixed order; the first shortest
    wins.
    """
    m = len(used)
    if m < 2:
        return None
    best: tuple[int, int, int, int, list[bool], int] | None = None
    for a in sorted({(m - 1) // 2, m // 2, (m + 1) // 2} - {0, m}):
        for lag in range(min(3, 1 << a)):
            for c in range(1 << m - a):
                if (shape := _geometry(n, m, table, a, lag, c)) is None:
                    continue
                cost = _cost(n, m, a, lag, c, *shape)
                if best is None or cost < best[0]:
                    best = (cost, a, lag, c, *shape)
    if best is None:
        return None
    _, a, lag, c, trail, last = best
    return _written(*_modular(n, used, table, a, lag, c, trail, last))


def _payload(table: str, w: int, y: int, c: int) -> str:
    """Block Y's payload: index i holds row (c - Y - i) mod B."""
    block, r = table[y * w : (y + 1) * w], (c - y) % w
    return block[r::-1] + block[:r:-1]


def _geometry(
    n: int, m: int, table: str, a: int, lag: int, c: int
) -> tuple[list[bool], int] | None:
    """Return which blocks end in a 0 and the last phase that reads a 1.

    Block Y's payload bit i is read at phase s0 + Y + Z + i, s0 = n + 1 + D -
    lag, and the fires sit at phases f = s0 + c (mod B).  Payload index i is
    row (r - i) mod B, r = (c - Y) mod B, so its last bit is row r + 1 and its
    last 1 the row's first 1 past r, found without building it.  Only rows
    with Y + Z below the lag, three at most, read a payload bit before the run:
    their early 1s append blocks D - lag + Y + Z + i instead, traced by
    :func:`_early`.  ``None`` where such a row's answer comes out wrong.
    """
    d, w = 1 << a, 1 << m - a
    s0 = n + 1 + d - lag
    trail = [table[y * w + (c - y + 1) % w] == "1" for y in range(d)]
    last = n + 1 + d
    for y in range(d):
        low, high, r = y * w, (y + 1) * w, (c - y) % w
        # Rows from z0 on read every payload bit in the run.
        if (z0 := max(0, lag - y)) >= w:
            pass
        elif (one := table.find("1", low + r + 1, high)) >= 0 or (
            one := table.find("1", low, low + r + 1)
        ) >= 0:
            last = max(last, s0 + y + w - 1 + (r + low - one) % w)
            # A row's 1 is read after the payload; on a fire it appends another.
            row = table.rfind("1", low + z0, high)
            if row >= 0:
                p1 = s0 + y + row - low + w + trail[y]
                last = max(last, p1 + ((p1 - s0 - c) % w == 0))
        for z in range(min(z0, w)):
            got = _early(n, table, (a, w, c), lag - y - z, (y, z), trail)
            if got[0] != table[low + z]:
                return None
            last = max(last, got[1])
    return trail, last


def _early(
    n: int,
    table: str,
    shape: tuple[int, int, int],
    early: int,
    at: tuple[int, int],
    trail: list[bool],
) -> tuple[str, int]:
    """Return row Z of block Y's answer and the last phase reading a 1.

    Its first ``early`` payload bits meet blocks' productions, the rest the
    run's.  The blocks a 1 appends are read after the payload, a 1 there on a
    fire appends a 1, and so does the row's own bit (index (c - Y - Z) mod B)
    if it is late.  The appended 1s are read last, each on a fire appending
    another.
    """
    a, w, c = shape
    (y, z), d = at, 1 << a
    base = n + 1 + d - early
    f = base - y - z + c
    payload = _payload(table, w, y, c)
    appended = "".join(
        _payload(table, w, d - early + i, c) + "0" * trail[d - early + i]
        for i in range(early)
        if payload[i] == "1"
    )
    own = (c - y - z) % w
    ones = int(own >= early and payload[own] == "1")
    last = base + payload.rfind("1")
    phase = base + w + trail[y]
    if (top := appended.rfind("1")) >= 0:
        last = max(last, phase + top)
        ones += appended[(f - phase) % w :: w].count("1")
    phase += len(appended)
    answer = "1" if ones else (appended or payload + "0" * trail[y])[-1]
    while ones:
        last = phase
        ones -= (phase - f) % w != 0
        phase += 1
    return answer, last


def _cost(
    n: int, m: int, a: int, lag: int, c: int, trail: list[bool], last: int
) -> int:
    """Return the layout's length in chars: productions, separators, queue."""
    d, w = 1 << a, 1 << m - a
    start, f = n + 1 + d, n + 1 + d - lag + c
    # Fires in start..last: phases congruent to f modulo w.
    first = start + (f - start) % w
    fires = 0 if first > last else (last - first) // w + 1
    inputs = (d - 1) + (w - 1) + 1 + (d - 1 - lag)
    return inputs + d * w + sum(trail) + fires + last + 1 + n + 1


def _modular(
    n: int,
    used: list[int],
    table: str,
    a: int,
    lag: int,
    c: int,
    trail: list[bool],
    last: int,
) -> tuple[list[str], list[str | InputSlot]]:
    """Return the productions and queue of the blocks read modulo B.

    The marker's rule appends its copy and D - 1 - lag zeros, so payloads pass
    the blocks; a block ends in a 0 only where its last bit is 1.
    """
    m = len(used)
    d, w = 1 << a, 1 << m - a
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
    rules.extend(_payload(table, w, y, c) + "0" * trail[y] for y in range(d))
    f = n + 1 + d - lag + c
    rules.extend("1" if (p - f) % w == 0 else "" for p in range(n + 1 + d, last + 1))
    return rules, queue


def _written(rules: Iterable[str], queue: Iterable[str | InputSlot]) -> TemplateLayout:
    return layout_fragments((";".join(rules) + ",", *queue))


def cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
