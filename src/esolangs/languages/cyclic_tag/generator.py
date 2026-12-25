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
:func:`tag_blocks` races them: the a = floor((m + 2)/3) high inputs pad to one
of D = 2^a blocks, and the low ones delay its read so one of its B payload bits
meets the only appending production.  The pointer passes one production a row,
so neither folds a constant or repeated span.

Size:
    3T + 2n + 1 chars at most by the row.  Blocks take
    T + D(D + 1)/2 + 3D + 3B + 2n + 5, about T + T^(2/3), in
    n + 3 + D + 2B steps in the worst case; n=10 random 1847: 1,425 chars.
    Symmetric tables count set bits: n=8 parity: 41 chars,
    n=8 and: 44 chars, n=16 and: 84 chars.
"""

from collections.abc import Iterable, Sequence
from functools import partial

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tag_blocks import tag_blocks
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    layout_fragments,
)
from esolangs.languages.cyclic_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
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
    if (blocks := _blocks(n, used, table)) is not None:
        drawn.append(blocks)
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


def _blocks(n: int, used: list[int], table: str) -> TemplateLayout | None:
    """Return the blocks' layout; one input leaves none to delay a block."""
    return _written(*tag_blocks(n, used, table, _INPUT)) if len(used) > 1 else None


def _written(rules: Iterable[str], queue: Iterable[str | InputSlot]) -> TemplateLayout:
    return layout_fragments((";".join(rules) + ",", *queue))


def cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
