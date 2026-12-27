"""Bitwise Cyclic Tag Boolean program generator: compiled tag productions.

Every program is a cyclic tag system, one ``1c`` a production bit and a ``0`` a
production, and the shortest ships.  The base counts the row in zeros: an
input's production appends its weight, and the marker behind the inputs appends
itself, then meets the row's production, empty for a 1 and ``0`` for a 0; the
last bit deleted is the answer.  Weights that take fewer sums than rows race the
row's, and blocks read modulo their length ship most random tables from six
inputs: a high 1 appends its weight, so the marker's copy meets block Y and
appends it after a low delay Z; a fire every B phases meets one payload bit,
the one at (c - Y - Z) mod B, so no block pads to align.

Constants delete the embedded inputs and a literal answer with a cyclic ``0``.
Emission is ``program,data``.

Size:
    at most 2T + 8D + 4B + 2n + 8 chars in D blocks of B rows, D near
    sqrt(T/2) ([ablations.compiled_blocks]); n=10 random 1847: 2,409
    chars, n=12 random 1847: 8,895 chars.
    A sum by the row index takes 3T + 2Z + 2n + 3 chars, Z the table's zeros;
    symmetric tables count set bits: n=8 parity: 56 chars,
    n=8 and: 62 chars.
"""

from __future__ import annotations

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


def _blocks(n: int, used: list[int], table: str) -> TemplateLayout | None:
    """Return the cheapest modular blocks; one input leaves none to delay."""
    m = len(used)
    if m < 2:
        return None
    # 8D + 4B is least near D = sqrt(T/2); a lag up to 2 pays where the first
    # blocks open with zeros, and each fire residue rotates the trailing zeros.
    plans = [
        (cost, a, lag, fire)
        for a in sorted({(m - 1) // 2, m // 2} - {0})
        if (1 << a) <= (1 << m - a) + 1
        for lag in range(3)
        for fire in range(1 << m - a)
        if (cost := _cost(n, m, table, a, lag, fire)) is not None
    ]
    _, a, lag, fire = min(plans)
    return _compiled(*_modular(n, used, table, a, lag, fire))


def _geometry(
    n: int, m: int, table: str, a: int, lag: int, fire: int
) -> tuple[list[bool], int] | None:
    """Return which blocks need a trailing 0 and the last phase reading a 1.

    Block Y's payload starts at phase s0 + Y + Z and holds row Z at index
    (c - Y - Z) mod B.  ``None`` if a payload 1 would meet a block's rule.
    """
    d, w = 1 << a, 1 << m - a
    q, s0 = n + 1, n + 1 + d - lag
    f = s0 - 1 + fire
    c = fire - 1

    def bit(y: int, i: int) -> str:
        return table[y * w + (c - y - i) % w]

    trail, last = [], q + d
    for y in range(d):
        block = table[y * w : (y + 1) * w]
        if "1" in (bit(y, i) for i in range(max(0, lag - y))):
            return None
        trail.append(bit(y, w - 1) == "1")
        if "1" not in block:
            continue
        top = next(i for i in range(w - 1, -1, -1) if bit(y, i) == "1")
        last = max(last, s0 + y + w - 1 + top)
        # The fire's 1 follows the payload; on a fire it appends another.
        p1 = s0 + y + block.rindex("1") + w + trail[y]
        last = max(last, p1 + ((p1 - f) % w == 0))
    return trail, last


def _cost(n: int, m: int, table: str, a: int, lag: int, fire: int) -> int | None:
    """Return the layout's length, or ``None`` where it is invalid."""
    if (shape := _geometry(n, m, table, a, lag, fire)) is None:
        return None
    trail, last = shape
    d, w = 1 << a, 1 << m - a
    f = n + d - lag + fire
    run = range(n + 1 + d, last + 1)
    inputs = 2 * (d - 1 + w - 1) + n + 2 * (d - lag) + 1
    blocks = d * (2 * w + 1) + 2 * sum(trail)
    return inputs + blocks + len(run) + 2 * sum((p - f) % w == 0 for p in run) + n + 2


def _modular(
    n: int, used: list[int], table: str, a: int, lag: int, fire: int
) -> tuple[list[str], list[str | InputSlot]]:
    """Return the productions and queue of the blocks read modulo B.

    The marker's rule appends its copy and D - 1 - lag zeros, so payloads pass
    the blocks; a block ends in a 0 only where its last bit is 1.
    """
    m = len(used)
    d, w = 1 << a, 1 << m - a
    shape = _geometry(n, m, table, a, lag, fire)
    assert shape is not None
    trail, last = shape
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
    c = fire - 1
    for y in range(d):
        payload = "".join(table[y * w + (c - y - i) % w] for i in range(w))
        rules.append(payload + "0" * trail[y])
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
