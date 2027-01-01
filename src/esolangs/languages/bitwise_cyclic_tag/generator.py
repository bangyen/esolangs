"""Bitwise Cyclic Tag Boolean program generator: compiled tag productions.

Termination answers: 0 = the data-string empties, 1 = the run repeats a
state.  Every program is a cyclic tag system, one ``1c`` a production bit and a
``0`` a production, and the shortest ships.  The base counts the row in zeros:
an input's production appends its weight, and the marker behind the inputs
appends itself, then meets the row's production alone: empty for a 0, so the
data empties; for a 1 a hop ``0^g 1``, g the productions before the next hop,
the last wrapping to the first, so the lone 1 laps the hops for ever.  Weights
that take fewer sums than rows race the row's, and so does a layout of them on
few sums: the sums wrap onto the inputs' own productions behind zeros padding
the marker (a 1 sum never on an input's, whose own 1s would fire a hop).
Blocks read modulo their length ship most random tables from six inputs: a
high 1 appends its weight, so the marker's copy meets block Y and appends it
after a low delay Z; a fire every B phases meets one payload bit, the one at
(c - Y - Z) mod B, so no block pads to align.  A payload ends one 0 after its
last 1, and an all-zero block is empty where the marker's zeros pass it.  Fire
p appends ``0^(last - p) 1``, last the latest phase reading a 1, so the fired
1 lands alone past it on a run of ``1`` productions that one hop closes through
the first fire's own zeros.  Cyclic tag's own program races too, compiled
command for command with its queue: its sums may weigh an input negatively,
the productions being a cycle, which wins where a comparison's or mirror's
weights cancel.

Constants: 0 deletes the embedded inputs and a ``0`` with a cyclic ``0``; 1 is
the one production ``1``, which keeps the data's 1s.  Emission is
``program,data``.

Size:
    2T + 8D + 15B + 2n + 8 chars at most on 252 sampled tables at n=5..12,
    in D blocks of B rows, D near sqrt(T/2) ([ablations.compiled_blocks]);
    n=10 random 1847: 2,824 chars, n=12 random 1847: 9,696 chars.
    A sum by the row index takes 5T + 4n + 5 chars, its hops one lap;
    Cyclic tag's signed sums compiled halve n=12 greater and palindrome;
    symmetric tables count set bits: n=8 parity: 79 chars,
    n=8 and: 59 chars.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Iterable, Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    layout_fragments,
)
from esolangs.languages.bitwise_cyclic_tag.descriptor import PAIR
from esolangs.languages.cyclic_tag.generator import _layout as _tag_layout

_INPUT = InputSlot(1, PAIR)


def bitwise_cyclic_tag(truth_table: str) -> str:
    """Return the BCT template computing ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # One production ``1``: the 0s die, the 1s persist and the data repeats.
        program = "110," if bit == "1" else "0,"
        return layout_fragments((program, *(_INPUT,) * n, bit))
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    drawn = [_summed(n, used, [1 << i for i in range(len(used))][::-1], table)]
    if (shared := signed_sum(table, len(used), negative=False)) is not None:
        drawn.append(_summed(n, used, shared.weights, shared.outputs))
        wrapped = None
        if len(shared.outputs) <= 256:
            wrapped = _wrapped(n, used, shared.weights, shared.outputs)
        if wrapped is not None:
            drawn.append(wrapped)
    if (blocks := _blocks(n, used, table)) is not None:
        drawn.append(blocks)
    drawn.append(_tag_compiled(truth_table))
    return min(drawn, key=lambda layout: len(layout.source))


def _summed(
    n: int, used: Sequence[int], weights: Sequence[int], table: str
) -> TemplateLayout:
    """Append each input's weight in zeros, then meet the sum's production."""
    # An ignored input's rule is empty: its symbol is deleted unread.
    zeros = dict(zip(used, weights, strict=True))
    rules: list[str | None] = [*("0" * zeros.get(i, 0) for i in range(n)), "1"]
    rules.extend(None if answer == "1" else "" for answer in table)
    return _compiled(_hops(rules), [*[_INPUT] * n, "1"])


def _hops(rules: Sequence[str | None]) -> list[str]:
    """Fill each ``None`` with a hop ``0^g 1`` to the next, cyclically.

    Only a lone 1 may read a hop: it lands alone on the next, and the state
    repeats after one lap.
    """
    size = len(rules)
    hops = [i for i, rule in enumerate(rules) if rule is None]
    out = [rule or "" for rule in rules]
    for k, j in enumerate(hops):
        out[j] = "0" * ((hops[(k + 1) % len(hops)] - j - 1) % size) + "1"
    return out


def _wrapped(
    n: int, used: Sequence[int], weights: Sequence[int], outputs: str
) -> TemplateLayout | None:
    """Return the shortest sum that wraps onto the inputs' own productions.

    E row productions follow the marker, P = n + 1 + E phases, and K zeros
    pad the data behind the marker, so sum S meets phase (n + 1 + K + S) mod P:
    a used input's zeros answer 0, an ignored input's empty rule 1, and the
    marker's ``1`` is met at the phase after it.  A 1 sum needs a row
    production: an input's own 1s would fire a hop on its.  E and K run over a
    fixed list.
    """
    zeros = dict(zip(used, weights, strict=True))
    best = None
    for rows in range(max(0, len(outputs) - n - 1), len(outputs) + 1):
        period = n + 1 + rows
        for pads in range(period):
            if (rules := _wrap_rules(n, zeros, outputs, rows, pads)) is None:
                continue
            queue: list[str | InputSlot] = [*[_INPUT] * n, "1", *["0"] * pads]
            layout = _compiled(_hops(rules), queue)
            if best is None or len(layout.source) < len(best.source):
                best = layout
    return best


def _wrap_rules(
    n: int, zeros: dict[int, int], outputs: str, rows: int, pads: int
) -> list[str | None] | None:
    """Return the productions, ``None`` for a hop, or ``None`` if a sum misses.

    Every sum must meet its answer.
    """
    period = n + 1 + rows
    tail: list[str | None] = [""] * rows
    fixed = [False] * rows
    for total, answer in enumerate(outputs):
        phase = (n + 1 + pads + total) % period
        if phase == n:
            phase = (phase + 1) % period
        if phase < n:
            # An input's production deletes the lone copy or appends zeros.
            if answer == "1":
                return None
            continue
        rule = None if answer == "1" else ""
        if fixed[phase - n - 1] and tail[phase - n - 1] != rule:
            return None
        tail[phase - n - 1], fixed[phase - n - 1] = rule, True
    if None not in tail:
        return None
    rules: list[str | None] = ["0" * zeros.get(i, 0) for i in range(n)]
    return [*rules, "1", *tail]


def _blocks(n: int, used: list[int], table: str) -> TemplateLayout | None:
    """Return the cheapest modular blocks; one input leaves none to delay."""
    m = len(used)
    if m < 2:
        return None
    # 8D + 4B is least near D = sqrt(T/2); a lag pays where the first blocks
    # open with zeros, and each fire residue rotates the zeros each payload
    # drops after its last 1.  A plan is priced from each block's ones alone.
    plans: list[tuple[int, int, int, int]] = []
    for a in sorted({(m - 1) // 2, m // 2} - {0}):
        d, w = 1 << a, 1 << m - a
        blocks = [table[y * w : (y + 1) * w] for y in range(d)]
        ones = [_ones(block[::-1]) for block in blocks]
        tops = [block.rfind("1") for block in blocks]
        for fire in range(w):
            spans = [_span(ones[y], (w - fire + y) % w, w) for y in range(d)]
            costs = ((_cost(n, w, spans, tops, lag, fire), lag) for lag in _lags(d))
            plans.extend((c, a, fire, lag) for c, lag in costs if c is not None)
    _, a, fire, lag = min(plans)
    return _compiled(*_modular(n, used, table, a, lag, fire))


def _lags(d: int) -> range:
    """Return the marker's lags to race, each below D: its zeros never run out."""
    return range(min(d, 8))


def _ones(bits: str) -> list[int]:
    """Return where ``bits`` holds a 1, in order."""
    return [i for i, bit in enumerate(bits) if bit == "1"]


def _span(ones: list[int], start: int, w: int) -> tuple[int, int] | None:
    """Return a rotated block's first and last 1, from its reversed block's ones."""
    if not ones:
        return None
    k = bisect_left(ones, start)
    first = ones[k] - start if k < len(ones) else ones[0] + w - start
    return first, (ones[k - 1] + w - start if k else ones[-1] - start)


def _rotated(table: str, d: int, w: int, fire: int) -> list[str]:
    """Return each block's bits as read: row Z at index (c - Y - Z) mod B."""
    rows = []
    for y in range(d):
        reverse = table[y * w : (y + 1) * w][::-1]
        start = (w - fire + y) % w
        rows.append(reverse[start:] + reverse[:start])
    return rows


def _payload(row: str, spare: int) -> str:
    """Cut a payload one 0 after its last 1; empty an all-zero one if zeros pass it."""
    if "1" in row:
        return row[: row.rindex("1") + 1] + "0"
    return "" if spare >= 1 else row


def _geometry(
    n: int,
    w: int,
    spans: list[tuple[int, int] | None],
    tops: list[int],
    lag: int,
    fire: int,
) -> tuple[int, int] | None:
    """Return the payloads' total length and the last phase reading a 1.

    Block Y's payload starts at phase s0 + Y + Z; ``spans`` holds each one's
    first and last 1, ``tops`` the last 1's row.  A payload ends one 0 after
    its last 1, and an all-zero block is empty where the marker's zeros pass
    it.  ``None`` if a payload 1 would meet a block's rule.
    """
    d = len(spans)
    s0 = n + 1 + d - lag
    f = s0 - 1 + fire
    total, last = 0, n + 1 + d
    for y, span in enumerate(spans):
        if span is None:
            total += 0 if d - 1 - lag >= 1 else w
            continue
        first, final = span
        if first < lag - y:
            return None
        total += final + 2
        last = max(last, s0 + y + w - 1 + final)
        # The fire's 1 follows the payload; on a fire it appends another.
        p1 = s0 + y + tops[y] + final + 2
        last = max(last, p1 + ((p1 - f) % w == 0))
    return total, last


def _fire_phases(n: int, d: int, w: int, lag: int, fire: int, last: int) -> range:
    """Return the fires: phases n + 1 + D .. last congruent to f modulo B."""
    f = n + d - lag + fire
    low = n + 1 + d
    return range(low + (f - low) % w, last + 1, w)


def _cost(
    n: int,
    w: int,
    spans: list[tuple[int, int] | None],
    tops: list[int],
    lag: int,
    fire: int,
) -> int | None:
    """Return the layout's length, or ``None`` where it is invalid."""
    if (shape := _geometry(n, w, spans, tops, lag, fire)) is None:
        return None
    total, last = shape
    d = len(spans)
    run = max(0, last + 1 - (n + 1 + d))
    fires = _fire_phases(n, d, w, lag, fire, last)
    inputs = 2 * (d - 1 + w - 1) + n + 2 * (d - lag) + 1
    cost = inputs + 2 * total + d + run + 2 * len(fires) + n + 2
    if not fires:
        return cost
    # Fire p's 0^(last - p); a lane of r "1"s, r the most payload bits behind
    # a fired 1; the hop's zeros to the first fire.
    zeros = (
        len(fires) * last
        - len(fires) * fires[0]
        - w * len(fires) * (len(fires) - 1) // 2
    )
    r = max(final + 1 - first for first, final in filter(None, spans))
    return cost + 2 * zeros + 3 * r + 2 * (fires[0] + 1) + 1


def _modular(
    n: int, used: list[int], table: str, a: int, lag: int, fire: int
) -> tuple[list[str], list[str | InputSlot]]:
    """Return the productions and queue of the blocks read modulo B.

    The marker's rule appends its copy and D - 1 - lag zeros, so payloads pass
    the blocks.  A fired 1 with k payload bits behind it lands alone at
    last + 1 + k, past every phase reading a payload 1; the lane's hop reaches
    the first fire, whose zeros carry the 1 back to last + 1.
    """
    m = len(used)
    d, w = 1 << a, 1 << m - a
    blocks = [table[y * w : (y + 1) * w] for y in range(d)]
    rows = _rotated(table, d, w, fire)
    spans = [_span(_ones(row), 0, w) for row in rows]
    shape = _geometry(n, w, spans, [b.rfind("1") for b in blocks], lag, fire)
    assert shape is not None
    _, last = shape
    payloads = [_payload(row, d - 1 - lag) for row in rows]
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
    rules.extend(payloads)
    fires = _fire_phases(n, d, w, lag, fire, last)
    rules.extend(
        "0" * (last - p) + "1" if p in fires else "" for p in range(n + 1 + d, last + 1)
    )
    if fires:
        r = max(len(x) - 1 - x.index("1") for x in payloads if "1" in x)
        rules += ["1"] * r + ["0" * fires[0] + "1"]
    return rules, queue


def _compiled(
    productions: Iterable[str], queue: list[str | InputSlot]
) -> TemplateLayout:
    """Compile a cyclic tag system: ``1c`` a production bit, then ``0``."""
    rules = "".join("".join("1" + bit for bit in rule) + "0" for rule in productions)
    return layout_fragments((rules + ",", *queue))


def _tag_compiled(truth_table: str) -> TemplateLayout:
    """Compile the tag system's own termination program command for command.

    Its productions and queue carry over; a state at a production boundary
    is the tag system's state, so a halt and a repeat answer alike.
    """
    head, *rest = _tag_layout(truth_table).fragments()
    assert isinstance(head, str)
    rules, queue = head.split(",", 1)
    return _compiled(rules.split(";"), [queue, *rest])


def bitwise_cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
