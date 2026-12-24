"""Cyclic tag Boolean program generator: a padded index, or a block and phase.

Each step deletes the queue's first bit and, if it was 1, appends the
current production; the production pointer advances either way.  Short
tables count the row in zeros.  The queue is the inputs, then a marker:

- Production i belongs to input i: a 1 appends one ``0`` per unit of the
  input's weight, so the queue gains ``row`` zeros.
- The marker meets production n, ``1``, re-appends itself, then meets its
  row's production: empty for a 1 (the marker is the last bit deleted),
  ``0`` for a 0 (the appended 0 is).  The queue then runs dry.

``0110`` on row 2 is ``00;0;1;0;;;0,101``.  A constant table is one empty
production: the inputs are deleted unread, then the literal answer.

Where the leading inputs leave only two tables, two walks run in turn
(:func:`tag_sums`): the queue is x, the marker, y.  The marker's copy meets
the production of x's index X among R, which appends R - 1 - X + b zeros, b
the first table's bit, and the marker again; that one so lands W + b past
the rows whatever X was, W the zeros y appended, and meets the second
table's production: n=12 random xor halves 2,505 chars against 5,077.

From five essential inputs the shorter of that and :func:`tag_blocks` ships:
the a = floor((m + 2)/3) high inputs pad to one of D = 2^a blocks, and the
low ones delay its read so one of its B payload bits meets the only
appending production.  The pointer passes one production a row, so neither
folds a constant or repeated span.  :class:`TagDiagram` races both: one round
a level keeps each level's distinct subtables once.  :func:`tag_walk` lets
the place in the cycle hold a small machine's state: from n=12, two adjacent
ones 3,907 chars at n=14 against 13,634.

Size:
    3T + 2n + 1 chars at most through n = 4.  Blocks take
    T + D(D + 1)/2 + 3D + 3B + 2n + 5, about T + T^(2/3), in
    n + 3 + D + 2B steps in the worst case.
    Symmetric tables, also on their essential inputs alone, count set bits
    from two inputs: n=8 parity: 41 chars,
    n=8 and: 40 chars, n=16 and: 72 chars.
    Inputs the table cannot tell apart otherwise share a weight, the
    productions by a count a class ([ablations.class_weights]).
    The shared diagram takes 3P(m-1) + (2P-1)N' + 2N'' + 3m + 2 + 2N with
    P = 3m + 2 + 2N, N' inner and N'' last-level nodes over m essential
    inputs: about P^2, under the blocks on narrow tables from n=14, in
    L0 + 2 + mP + Pm(m-1)/2 steps for an L0-bit queue.
"""

from collections.abc import Iterable

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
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
from esolangs.languages.cyclic_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)


def cyclic_tag(truth_table: str) -> str:
    """Return an ordered queue embed with final-deletion output."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments((",", *(_INPUT,) * n, bit))
    used = essential_inputs(truth_table, n)
    projected = read_at(truth_table, used, n)
    direct = min(
        (_written(*system) for system in tag_sums(truth_table, n, _INPUT)),
        key=_source_length,
    )
    if len(used) < 2 or counted_outputs(projected, len(used)) is not None:
        return direct
    blocks = _written(*tag_blocks(n, used, projected, _INPUT))
    best = min(direct, blocks, key=_source_length)
    plan = TagDiagram(n, used, projected, _INPUT)
    # Productions, one separator fewer, the comma and the queue.
    if plan.rule_bits() + plan.period + plan.queue_bits() < len(best.source):
        best = _written(plan.productions(), plan.queue())
    if (walk := tag_walk(n, used, projected, _INPUT, len(best.source))) is not None:
        best = min(best, _written(*walk), key=_source_length)
    return best


def _written(rules: Iterable[str], queue: Iterable[str | InputSlot]) -> TemplateLayout:
    return layout_fragments((";".join(rules) + ",", *queue))


def _source_length(layout: TemplateLayout) -> int:
    return len(layout.source)


def cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
