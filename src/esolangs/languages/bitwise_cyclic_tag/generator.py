"""Bitwise Cyclic Tag Boolean program generator: compiled tag productions.

Every program is a cyclic tag system, one ``1c`` a production bit and a ``0`` a
production, and the shortest ships.  The base counts the row in zeros: an
input's production appends its weight, and the marker behind the inputs appends
itself, then meets the row's production, empty for a 1 and ``0`` for a 0; the
last bit deleted is the answer.  Weights that take fewer sums than rows race the
row's, and so do two layouts of them on few sums: the sums wrap onto the
inputs' own productions behind zeros padding the marker, and parity puts a 0
behind each input.  Blocks read modulo their length ship most random tables
from six inputs: a high 1 appends its weight, so the marker's copy meets block
Y and appends it after a low delay Z; a fire every B phases meets one payload
bit, the one at (c - Y - Z) mod B, so no block pads to align.  A payload ends
one 0 after its last 1, and an all-zero block is empty where the marker's
zeros pass it.

Constants delete the embedded inputs and a literal answer with a cyclic ``0``.
Emission is ``program,data``.

Size:
    at most 2T + 8D + 4B + 2n + 8 chars in D blocks of B rows, D near
    sqrt(T/2) ([ablations.compiled_blocks]); n=10 random 1847: 2,359
    chars, n=12 random 1847: 8,787 chars.
    A sum by the row index takes 3T + 2Z + 2n + 3 chars, Z the table's zeros;
    symmetric tables count set bits: n=8 parity: 53 chars,
    n=8 and: 39 chars.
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

_INPUT = InputSlot(1, PAIR)


def bitwise_cyclic_tag(truth_table: str) -> str:
    """Return the BCT template computing ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments(("0,", *(_INPUT,) * n, bit))
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    drawn = [_summed(n, used, [1 << i for i in range(len(used))][::-1], table)]
    if (shared := signed_sum(table, len(used), negative=False)) is not None:
        drawn.append(_summed(n, used, shared.weights, shared.outputs))
        if len(shared.outputs) <= 256:
            wrapped = _wrapped(n, used, shared.weights, shared.outputs)
            alternating = _alternating(n, used, shared.weights, shared.outputs)
            drawn.extend(lay for lay in (wrapped, alternating) if lay is not None)
    if (blocks := _blocks(n, used, table)) is not None:
        drawn.append(blocks)
    return min(drawn, key=lambda layout: len(layout.source))


def _summed(
    n: int, used: Sequence[int], weights: Sequence[int], table: str
) -> TemplateLayout:
    """Append each input's weight in zeros, then meet the sum's production."""
    # An ignored input's rule is empty: its symbol is deleted unread.
    zeros = dict(zip(used, weights, strict=True))
    rules = ["0" * zeros.get(i, 0) for i in range(n)] + ["1"]
    rules.extend("" if answer == "1" else "0" for answer in table)
    return _compiled(rules, [*[_INPUT] * n, "1"])


def _wrapped(
    n: int, used: Sequence[int], weights: Sequence[int], outputs: str
) -> TemplateLayout | None:
    """Return the shortest sum that wraps onto the inputs' own productions.

    E row productions follow the marker, P = n + 1 + E phases, and K zeros
    pad the data behind the marker, so sum S meets phase (n + 1 + K + S) mod P:
    a used input's zeros answer 0, an ignored input's empty rule 1, and the
    marker's ``1`` is met at the phase after it.  E and K run over a fixed list.
    """
    zeros = dict(zip(used, weights, strict=True))
    best = None
    for rows in range(max(0, len(outputs) - n - 1), len(outputs) + 1):
        period = n + 1 + rows
        for pads in range(period):
            if (rules := _wrap_rules(n, zeros, outputs, rows, pads)) is None:
                continue
            queue: list[str | InputSlot] = [*[_INPUT] * n, "1", *["0"] * pads]
            layout = _compiled(rules, queue)
            if best is None or len(layout.source) < len(best.source):
                best = layout
    return best


def _wrap_rules(
    n: int, zeros: dict[int, int], outputs: str, rows: int, pads: int
) -> list[str] | None:
    """Return the productions where every sum meets its answer, else ``None``."""
    period = n + 1 + rows
    tail: list[str | None] = [None] * rows
    for total, answer in enumerate(outputs):
        phase = (n + 1 + pads + total) % period
        if phase == n:
            phase = (phase + 1) % period
        if phase < n:
            if (zeros.get(phase, 0) > 0) != (answer == "0"):
                return None
            continue
        rule = "" if answer == "1" else "0"
        if tail[phase - n - 1] not in (None, rule):
            return None
        tail[phase - n - 1] = rule
    return ["0" * zeros.get(i, 0) for i in range(n)] + ["1"] + [r or "" for r in tail]


def _alternating(
    n: int, used: Sequence[int], weights: Sequence[int], outputs: str
) -> TemplateLayout | None:
    """Parity: a 0 pad behind each input, so the copy meets a pad on odd sums."""
    alternate = "".join("01"[total & 1] for total in range(len(used) + 1))
    if len(used) != n or any(w != 1 for w in weights) or outputs != alternate:
        return None
    queue: list[str | InputSlot] = [_INPUT, "0"] * n
    return _compiled(["0", ""] * n + ["1"], [*queue, "1"])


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
        if d > w + 1:
            continue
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
    f = n + d - lag + fire
    low = n + 1 + d
    run = max(0, last + 1 - low)
    # The fires: run phases P = f mod B.
    first = low + (f - low) % w
    fires = (last - first) // w + 1 if first <= last else 0
    inputs = 2 * (d - 1 + w - 1) + n + 2 * (d - lag) + 1
    return inputs + 2 * total + d + run + 2 * fires + n + 2


def _modular(
    n: int, used: list[int], table: str, a: int, lag: int, fire: int
) -> tuple[list[str], list[str | InputSlot]]:
    """Return the productions and queue of the blocks read modulo B.

    The marker's rule appends its copy and D - 1 - lag zeros, so payloads pass
    the blocks.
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
    f = n + d - lag + fire
    rules.extend("1" if (p - f) % w == 0 else "" for p in range(n + 1 + d, last + 1))
    return rules, queue


def _compiled(
    productions: Iterable[str], queue: list[str | InputSlot]
) -> TemplateLayout:
    """Compile a cyclic tag system: ``1c`` a production bit, then ``0``."""
    rules = "".join("".join("1" + bit for bit in rule) + "0" for rule in productions)
    return layout_fragments((rules + ",", *queue))


def bitwise_cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
