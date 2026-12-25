"""Bitwise Cyclic Tag Boolean program generator: compiled tag productions.

Every program is a cyclic tag system, one ``1c`` a production bit and a ``0`` a
production, and the shortest ships.  The base counts the row in zeros: an
input's production appends its weight, and the marker behind the inputs appends
itself, then meets the row's production, empty for a 1 and ``0`` for a 0; the
last bit deleted is the answer.  Weights that take fewer sums than rows race the
row's, and :func:`tag_blocks` ships most random tables from six inputs.

Constants delete the embedded inputs and a literal answer with a cyclic ``0``.
Emission is ``program,data``.

Size:
    2T + D^2 + 6D + 4B + 2n + 6 chars in blocks, D = 2^((n+2)//3)
    blocks of B rows ([ablations.compiled_blocks]), independent of the
    table's values; n=10 random 1847: 2,682 chars, n=12 random 1847:
    9,598 chars.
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
from esolangs.generation.tag_blocks import tag_blocks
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
    """Return the blocks' layout; one input leaves none to delay a block."""
    return _compiled(*tag_blocks(n, used, table, _INPUT)) if len(used) > 1 else None


def _compiled(
    productions: Iterable[str], queue: list[str | InputSlot]
) -> TemplateLayout:
    """Compile a cyclic tag system: ``1c`` a production bit, then ``0``."""
    rules = "".join("".join("1" + bit for bit in rule) + "0" for rule in productions)
    return layout_fragments((rules + ",", *queue))


def bitwise_cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
