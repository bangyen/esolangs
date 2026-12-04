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

From five essential inputs the shorter of that and :func:`_blocks` ships:
the a = floor((m + 2)/3) high inputs pad to one of D = 2^a blocks, and the
low ones delay its read so one of its B payload bits meets the only
appending production.  The pointer passes one production a row, so neither
folds a constant or repeated span.  :class:`TagDiagram` races both: one round
a level keeps each level's distinct subtables once.

Size:
    3T + 2n + 1 chars at most through n = 4.  Blocks take
    T + D(D + 1)/2 + 3D + 3B + 2n + 5, about T + T^(2/3), in
    n + 3 + D + 2B steps in the worst case.
    Symmetric tables count set bits from two inputs: n=8 parity: 41 chars,
    n=8 and: 40 chars, n=16 and: 72 chars.
    The shared diagram takes 3P(m-1) + (2P-1)N' + 2N'' + 3m + 2 + 2N with
    P = 3m + 2 + 2N, N' inner and N'' last-level nodes over m essential
    inputs: about P^2, under the blocks on narrow tables from n=14, in
    L0 + 2 + mP + Pm(m-1)/2 steps for an L0-bit queue.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import essential_inputs, input_weights, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.tag_diagram import TagDiagram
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


def _blocks(n: int, used: list[int], table: str) -> TemplateLayout:
    """Select a block by the high inputs, then a bit in it by the low ones.

    The queue is the inputs with a marker ``1`` after the a high ones.  A
    high 1 appends its weight in zeros, so the marker's copy meets block Y
    (production Q + Y, Q = n + 1) and appends it; a low 1 appends its weight
    after that copy, delaying the block by Z.  Block Y opens with D - Y
    zeros, so its payload bit k is always read at phase Q + 1 + D + Z + k,
    in a run of empty productions save one at Q + D + B, which appends ``1``.
    Only payload bit B - 1 - Z meets it; the payload stores the row's B
    answers reversed, and a trailing 0 is deleted last otherwise.
    """
    m = len(used)
    # D near (3T)**(1/3) minimizes DB + D**2/2 + 3B: this split matches the
    # size argmin for every m from 5 to 40, where the blocks can win.
    a = (m + 2) // 3
    b = m - a
    d, w = 1 << a, 1 << b
    rank = {slot: k for k, slot in enumerate(used)}
    rules: list[str] = []
    queue: list[str | InputSlot] = []
    for slot in range(n):
        k = rank.get(slot)
        if k is None:
            rules.append("")  # deleted unread
        elif k < a:
            rules.append("0" * (1 << (a - 1 - k)))
        else:
            rules.append("0" * (1 << (m - 1 - k)))
        queue.append(_INPUT)
        if k == a - 1:
            rules.append("1")
            queue.append("1")
    q = n + 1
    for y in range(d):
        payload = "".join(table[y * w + w - 1 - k] for k in range(w))
        rules.append("0" * (d - y) + payload + "0")
    fire = q + d + w
    rules.extend("1" if p == fire else "" for p in range(q + d, q + d + 2 * w + 3))
    return layout_fragments((";".join(rules) + ",", *queue))


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments((",", *(_INPUT,) * n, bit))
    if (outputs := counted_outputs(truth_table, n)) is not None:
        return _padded([1] * n, outputs, n)
    direct = _direct(truth_table, n)
    used = essential_inputs(truth_table, n)
    if len(used) < 2:
        return direct
    projected = read_at(truth_table, used, n)
    best = min(
        direct, _blocks(n, used, projected), key=lambda layout: len(layout.source)
    )
    plan = TagDiagram(n, used, projected, _INPUT)
    # Productions, one separator fewer, the comma and the queue.
    if plan.rule_bits() + plan.period + plan.queue_bits() < len(best.source):
        rules = ";".join(plan.productions())
        return layout_fragments((rules + ",", *plan.queue()))
    return best


def _direct(truth_table: str, n: int) -> TemplateLayout:
    """Count the row in zeros, then meet its production."""
    # An ignored input's rule is empty: its symbol is deleted unread.
    weights, table = input_weights(truth_table, n)
    return _padded(weights, table, n)


def _padded(weights: tuple[int, ...] | list[int], table: str, n: int) -> TemplateLayout:
    """Build the direct walk for positional or unit weights."""
    rules = ["0" * weight for weight in weights]
    # AND/NOR pass [ablations.trick_prototype_20261102_minority_named].
    # Marker10 leaves zero last unless the selected row appends a one.
    # That one fires two slots later; AND needs two empty guards, NOR
    # already has that empty slot in its table. The exact saving is T-3-g.
    guards = 2 if table[-1] == "1" else 0
    if (
        table.count("1") == 1
        and (table[0] == "1" or table[-1] == "1")
        and len(table) > 3 + guards
    ):
        rules.append("10")
        rules.extend("1" if answer == "1" else "" for answer in table)
        rules.extend([""] * guards)
        return layout_fragments((";".join(rules) + ",", *(_INPUT,) * n, "1"))
    rules.append("1")
    # The marker is the last bit deleted when its row's rule is empty (a 1);
    # a 0 appends one 0 that is deleted last.
    rules.extend("" if answer == "1" else "0" for answer in table)
    return layout_fragments((";".join(rules) + ",", *(_INPUT,) * n, "1"))


def cyclic_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
