"""Bitwise Cyclic Tag Boolean program generator: compiled tag productions.

Cyclic tag's block layout (:func:`tag_blocks`), one ``1c`` a production bit
and a ``0`` a production, ships from three inputs.  The shared tag diagram
(:class:`TagDiagram`), compiled alike, races it, and so does
:func:`tag_walk`, where the place in the program holds a small machine's
state: two adjacent ones at n=14 7,336 chars against 27,028.

Below that the table is a forward walk.  Input ``i`` appends three zeros per
unit of its place value over pairs of rows, the lowest input two, and a
sentinel ``1`` lands behind them.  A cell ``1 a 0 b 1 0 0`` holds two rows
and eats three zeros whatever ``b`` is (``b`` is a delete when 0, the operand of
the next ``1`` when 1), so the walk arrives at cell ``index // 2``; the sentinel
fires ``a`` or, two zeros later, ``b``, and the trailing ``00`` eats a 1 answer
so no indexed row cascades; a 0 answer is inert and the next delete eats it.
Symmetric tables, also on their essential inputs alone, walk to their count
of set bits; inputs the table cannot tell apart otherwise share a weight, and
the walk arrives at a count a class: the even inputs' count above the odd
ones' at n=10 is 487 chars against 2,682, a table no named witness reaches.
Where the leading inputs leave only two tables, cyclic tag's two walks run
in turn, compiled alike (:func:`_halves`): n=12 random xor halves 4,800
chars against 9,598.
Constants delete the embedded inputs and a literal answer with a cyclic ``0``.
Emission is ``program,data``.

Size:
    2T + D^2 + 6D + 4B + 2n + 6 chars from three inputs, D = 2^((n+2)//3)
    blocks of B rows ([ablations.compiled_blocks]), independent of the
    table's values; n=10 random 1847: 2,682 chars, n=12 random 1847:
    9,598 chars.
    Symmetric tables count set bits from three inputs, or walk two halves
    where shorter: n=8 parity: 70 chars, n=8 and: 76 chars.
    The compiled diagram is twice the tag productions plus P, under
    the blocks on narrow tables from n=14; every tag step runs its
    production's commands, so it takes up to ceil(S/P) passes over the program.
"""

from __future__ import annotations

from collections.abc import Iterable

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tag_blocks import tag_blocks
from esolangs.generation.tag_diagram import TagDiagram
from esolangs.generation.tag_walk import tag_walk
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    layout_fragments,
)
from esolangs.languages.bitwise_cyclic_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)

#: The constant bit held behind the inputs, read after every walk zero.
_SENTINEL = "1"


def _read(weight: int) -> str:
    """One input's command: zeros it appends when set, then the ``0`` eating its bit."""
    if weight == 1:
        return "10" * 2 + "0"
    return "10" * (3 * (weight // 2)) + "0"


def bitwise_cyclic_tag(truth_table: str) -> str:
    """Return the BCT template computing ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments(("0,", *(_INPUT,) * n, bit))
    used = essential_inputs(truth_table, n)
    weights, table = lookup = input_weights(truth_table, n)
    outputs = counted_outputs(table, len(used))
    if outputs is None:
        lookups = signed_sums(lookup)
    else:
        lookups = [SignedSum(tuple(map(bool, weights)), 0, outputs)]
    lookups += [
        SignedSum(tuple(-weight for weight in signs), 1 - len(rows) - low, rows[::-1])
        for signs, low, rows in lookups
        if low
    ]
    counted = []
    for signs, low, answers in lookups:
        # A set bit advances a complete two-row cell a unit of its weight,
        # interchangeable inputs sharing one; use each cell's first entry.
        # An ignored input appends nothing: its command is a bare ``0``.
        # The commands are a cycle, so ``-w`` is the pass's deletions less 3w
        # zeros; the sentinel appends the start, ``-low`` units.
        period = n + 1 + 3 * len(answers)
        reads = "".join("10" * (3 * weight % period) + "0" for weight in signs)
        rows = "".join("1" + answer + "00100" for answer in answers)
        start = "10" * (-3 * low)
        counted.append(
            layout_fragments((f"{reads}{start}110{rows},", *(_INPUT,) * n, _SENTINEL))
        )
    # An ignored input appends nothing either way: its command is a bare ``0``.
    reads = "".join(_read(weight) for weight in weights)
    rows = "".join(
        "1" + table[i] + "0" + table[i + 1] + "100" for i in range(0, len(table), 2)
    )
    positional = layout_fragments(
        (f"{reads}1{_SENTINEL}0{rows},", *(_INPUT,) * n, _SENTINEL)
    )
    # Counting costs a fixed 9 characters more, so it loses only below n=3.
    best = min([positional, *counted], key=lambda layout: len(layout.source))
    if len(used) < 2:
        return best
    projected = read_at(truth_table, used, n)
    for m, bits, joined in split_tables(projected, len(used)):
        halves = _halves(n, used[:m], used[m:], bits, joined)
        best = min(best, halves, key=lambda layout: len(layout.source))
    blocks = _compiled(*tag_blocks(n, used, projected, _INPUT))
    best = min(best, blocks, key=lambda layout: len(layout.source))
    plan = TagDiagram(n, used, projected, _INPUT)
    # A ``1`` per production bit, a closing ``0`` each, the comma and queue.
    size = 2 * plan.rule_bits() + plan.period + 1 + plan.queue_bits()
    if size < len(best.source):
        best = _compiled(plan.productions(), plan.queue())
    if (walk := tag_walk(n, used, projected, _INPUT, len(best.source))) is not None:
        best = min(best, _compiled(*walk), key=lambda layout: len(layout.source))
    return best


def _positive(table: str) -> list[WeightedLookup]:
    """Return ``table``'s row index and its counted ones, no weight negative."""
    plain = input_weights(table, len(table).bit_length() - 1)
    return [plain, *counted_lookups(plain)]


def _halves(
    n: int, early: list[int], late: list[int], bits: str, joined: str
) -> TemplateLayout:
    """Walk to the first table's bit, then walk on from it to the second's.

    The queue is x, the marker, y.  The marker's copy meets the production of
    x's index X among R, which appends R - 1 - X + b zeros, b the first
    table's bit, and the marker again; that one so lands W + b past the rows
    whatever X was, W the zeros y appended, and meets the second table's
    production.  The second table takes the bit as its lowest input.
    """
    lead = early[-1] + 1
    half = len(joined) // 2
    second = "".join(a + b for a, b in zip(joined[:half], joined[half:], strict=True))
    found = []
    for first in _positive(bits):
        weight = dict(zip(early, first.weights, strict=True))
        top = len(first.table) - 1
        for rest in _positive(second):
            later = dict(zip(late, rest.weights[:-1], strict=True))
            rules = ["0" * weight.get(i, 0) for i in range(lead)] + ["1"]
            rules += ["0" * later.get(i, 0) for i in range(lead, n)]
            rules += [
                "0" * (top - at + rest.weights[-1] * (bit == "1")) + "1"
                for at, bit in enumerate(first.table)
            ]
            rules += ["" if answer == "1" else "0" for answer in rest.table]
            queue: list[str | InputSlot] = [_INPUT] * lead + ["1"]
            found.append(_compiled(rules, queue + [_INPUT] * (n - lead)))
    return min(found, key=lambda layout: len(layout.source))


def _compiled(
    productions: Iterable[str], queue: list[str | InputSlot]
) -> TemplateLayout:
    """Compile a cyclic tag system: ``1c`` a production bit, then ``0``."""
    rules = "".join("".join("1" + bit for bit in rule) + "0" for rule in productions)
    return layout_fragments((rules + ",", *queue))


def bitwise_cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
