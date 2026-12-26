"""im a queue Boolean program generator: a marker bit fires one word of the table.

Every input is enqueued first, so each stands at the front once.  An input of
weight ``w`` then enqueues ``w`` zeros if it is 1.  The first half of them put
their row ``r`` of ``G`` in zeros before a marker 1, and one cell per row
follows: ``0b`` for each of its ``g`` entries, then ``;``.  The marker is at the
front in cell ``r`` alone, so only that word is enqueued, whole, at two
characters an entry.  It sits ``r`` places late, so cell ``j`` enqueues
``G - 1 - j`` zeros before its word.

The other inputs' zeros come before the word, stored backwards with a 0 behind
it, so ``g - 1`` removals leave its entry in front; ``01`` copies a 1 to the
end, and what is left is removed.

A sum of the inputs with positive weights that decides the table enqueues one
word outright, an entry a sum (n=12 majority 9,832 -> 118 chars, 2026-12-26).

A table few states answer also races a walk (:mod:`.walk`): the program loops,
so a pass an input reads one copy of the states: n=12 two adjacent ones 9,832 ->
855 chars, and 954 at n=14 (2026-12-26).

Size:
    O(T) chars: G is about sqrt(T/2), and the cells' zeros take G^2.
    n=4 parity: 46 chars, n=8 random 1847: 748 chars,
    n=12 random 1847: 9,832 chars.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.im_a_queue.descriptor import PAIR
from esolangs.languages.im_a_queue.walk import looped

_INPUT = InputSlot(1, PAIR)


def im_a_queue(truth_table: str) -> str:
    """Return the template computing ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # The answer goes in last and comes out last.
        return layout_fragments((*("1", _INPUT) * n, "1" + bit + ";" * (n + 2)))
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    k = len(used)
    # An ignored input enqueues nothing.
    weights = [0] * n
    for at, place in enumerate(used):
        weights[place] = 1 << (k - 1 - at)
    high = _high(k)
    routes = [_split(table, weights, used[high]) if high > 0 else _word(table, weights)]
    if (summed := signed_sum(table, k, negative=False)) is not None:
        for place, weight in zip(used, summed.weights, strict=True):
            weights[place] = weight
        routes.append(_word(summed.outputs, weights))
    layout = layout_fragments((*("1", _INPUT) * n, min(routes, key=len)))
    found = machine(truth_table) if n > 1 else None
    if found is None:
        return layout
    return min(layout, looped(found, n, _INPUT), key=lambda each: len(each.source))


def _high(inputs: int) -> int:
    """Return how many inputs pick a row."""
    return (inputs - 1) // 2


def _split(table: str, weights: Sequence[int], split: int) -> str:
    """Return all that follows the reads, the inputs before ``split`` picking a row."""
    width = 2 * max(weights[split:])
    row = [weight // width for weight in weights[:split]]
    body = _take(row) + "11" + _take(weights[split:])
    for at in range(0, len(table), width):
        zeros = (len(table) - at) // width - 1
        word = reversed(table[at : at + width])
        body += "00" * zeros + "".join("0" + bit for bit in word) + ";"
    return body + _pick(width)


def _word(entries: str, weights: Sequence[int]) -> str:
    """Enqueue ``entries`` as one word, behind the inputs' zeros."""
    word = "".join("1" + bit for bit in reversed(entries))
    return _take(weights) + word + _pick(len(entries))


def _take(weights: Sequence[int]) -> str:
    """Remove each input, after its weight in zeros."""
    return "".join("00" * weight + ";" for weight in weights)


def _pick(width: int) -> str:
    """Print the front entry of a word of ``width`` and empty the queue."""
    return "10" + ";" * (width - 1) + "01" + ";" * (width + 3)


def im_a_queue_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
