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
(:func:`_halves`): the queue is x, the marker, y.  The marker's copy meets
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

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import (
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
    counted = counted_outputs(read_at(truth_table, used, n), len(used))
    if counted is not None:
        # Symmetric on the inputs it reads: an ignored one weighs nothing.
        return _padded([int(i in used) for i in range(n)], counted, n)
    direct = _direct(truth_table, n)
    if len(used) < 2:
        return direct
    for weights, low, answers in signed_sums(input_weights(truth_table, n)):
        if not low:
            # Interchangeable inputs share a weight: the answers by a count a class.
            built = [_padded(weights, answers, n)]
        else:
            negated = [-weight for weight in weights]
            built = [
                _wrapped(weights, low, answers, n),
                _wrapped(negated, 1 - len(answers) - low, answers[::-1], n),
            ]
        direct = min(direct, *built, key=_source_length)
    projected = read_at(truth_table, used, n)
    for m, bits, joined in split_tables(projected, len(used)):
        halves = _halves(n, used[:m], used[m:], bits, joined)
        direct = min(direct, halves, key=_source_length)
    rules, queue = tag_blocks(n, used, projected, _INPUT)
    blocks = layout_fragments([";".join(rules) + ",", *queue])
    best = min(direct, blocks, key=_source_length)
    plan = TagDiagram(n, used, projected, _INPUT)
    # Productions, one separator fewer, the comma and the queue.
    if plan.rule_bits() + plan.period + plan.queue_bits() < len(best.source):
        best = layout_fragments((";".join(plan.productions()) + ",", *plan.queue()))
    if (walk := tag_walk(n, used, projected, _INPUT, len(best.source))) is not None:
        rules, queue = walk
        walked = layout_fragments([";".join(rules) + ",", *queue])
        best = min(best, walked, key=_source_length)
    return best


def _source_length(layout: TemplateLayout) -> int:
    return len(layout.source)


def _direct(truth_table: str, n: int) -> TemplateLayout:
    """Count the row in zeros, then meet its production."""
    # An ignored input's rule is empty: its symbol is deleted unread.
    weights, table = input_weights(truth_table, n)
    return _padded(weights, table, n)


def _positive(table: str) -> list[WeightedLookup]:
    """Return ``table``'s row index and its counted ones, no weight negative."""
    plain = input_weights(table, len(table).bit_length() - 1)
    return [plain, *counted_lookups(plain)]


def _halves(
    n: int, early: list[int], late: list[int], bits: str, joined: str
) -> TemplateLayout:
    """Walk to the first table's bit, then walk on from it to the second's.

    The second table takes the bit as its lowest input, so that a row's
    production appends only one zero more for it.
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
            queue: list[str | InputSlot] = (
                [_INPUT] * lead + ["1"] + [_INPUT] * (n - lead)
            )
            found.append(layout_fragments((";".join(rules) + ",", *queue)))
    return min(found, key=_source_length)


def _wrapped(
    weights: tuple[int, ...] | list[int], low: int, table: str, n: int
) -> TemplateLayout:
    """Build the walk by signed weights: the productions are a cycle.

    So ``-w`` is the period less w in zeros, and the marker's own production
    appends ``-low`` more before it.
    """
    period = n + 1 + len(table)
    rules = ["0" * (weight % period) for weight in weights]
    rules.append("0" * -low + "1")
    rules.extend("" if answer == "1" else "0" for answer in table)
    return layout_fragments((";".join(rules) + ",", *(_INPUT,) * n, "1"))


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
