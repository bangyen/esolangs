"""Bitwise Cyclic Tag Boolean program generator: compiled tag productions.

Every program is a cyclic tag system, one ``1c`` a production bit and a ``0`` a
production, and the shortest ships.  :func:`tag_sums` counts a weighted sum of
the inputs in zeros, then meets that sum's production: three to five inputs,
symmetric and weighted tables, and two tables in turn where the leading inputs
leave only two (n=12 ``a < b``: 6,024 -> 2,090 chars).  :func:`tag_blocks` ships
most random tables from six inputs.  :class:`TagDiagram` keeps each level's
distinct subtables once, and in :func:`tag_walk` the place in the program holds
a small machine's state: two adjacent ones at n=14 7,336 chars against 27,028.

Constants delete the embedded inputs and a literal answer with a cyclic ``0``.
Emission is ``program,data``.

Size:
    2T + D^2 + 6D + 4B + 2n + 6 chars in blocks, D = 2^((n+2)//3)
    blocks of B rows ([ablations.compiled_blocks]), independent of the
    table's values; n=10 random 1847: 2,682 chars, n=12 random 1847:
    9,598 chars.
    A sum by the row index takes 3T + 2Z + 2n + 3 chars, Z the table's zeros;
    symmetric tables count set bits: n=8 parity: 56 chars,
    n=8 and: 52 chars.
    The compiled diagram is twice the tag productions plus P, under
    the blocks on narrow tables from n=14; every tag step runs its
    production's commands, so it takes up to ceil(S/P) passes over the program.
"""

from __future__ import annotations

from collections.abc import Iterable

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tag_blocks import tag_blocks
from esolangs.generation.tag_diagram import TagDiagram
from esolangs.generation.tag_sums import tag_sums
from esolangs.generation.tag_walk import tag_walk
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
    projected = read_at(truth_table, used, n)
    best = min(
        (_compiled(*system) for system in tag_sums(truth_table, n, _INPUT)),
        key=lambda layout: len(layout.source),
    )
    if len(used) < 2:
        return best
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


def _compiled(
    productions: Iterable[str], queue: list[str | InputSlot]
) -> TemplateLayout:
    """Compile a cyclic tag system: ``1c`` a production bit, then ``0``."""
    rules = "".join("".join("1" + bit for bit in rule) + "0" for rule in productions)
    return layout_fragments((rules + ",", *queue))


def bitwise_cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
