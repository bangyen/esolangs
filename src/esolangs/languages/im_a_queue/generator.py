"""im a queue Boolean program generator: a marker bit fires one word of the table.

Termination answers: 0 = a ``;`` on the empty queue halts, 1 = the pass ends
with the queue empty, so the loop starts the run over: a repeated state.

Every input is enqueued first, so each stands at the front once.  An input of
weight ``w`` then enqueues ``w`` zeros if it is 1.  The first half of them put
their row ``r`` of ``G`` in zeros before a marker 1, and one cell per row
follows: ``0b`` for each of its ``g`` entries, then ``;``.  The marker is at the
front in cell ``r`` alone, so only that word is enqueued, whole, at two
characters an entry.  It sits ``r`` places late, so cell ``j`` enqueues
``G - 1 - j`` zeros before its word.

The other inputs' zeros come before the word, stored backwards with a 0 behind
it, so ``g - 1`` removals leave its entry e in front of s + 1 bits, s the low
inputs' sum.  ``00^g 01`` lets e = 1 enqueue g zeros and a 1; g + 2 removals
then halt e = 0, whose s + 2 bits run out, and leave e = 1's ``0^s 1``, which
``(01;)^(g-1) ;`` empties: the 1 rotates while the zeros go, then goes itself.

A sum of the inputs with positive weights that decides the table enqueues one
word outright, an entry a sum (n=12 majority 180 chars).

Constants enqueue the inputs, then remove them: one ``;`` more halts a 0.

Size:
    O(T) chars: G is about sqrt(T/2), and the cells' zeros take G^2.
    n=4 parity: 68 chars, n=8 random 1847: 905 chars,
    n=12 random 1847: 10,469 chars.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.im_a_queue.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)


def im_a_queue(truth_table: str) -> str:
    """Return the template computing ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments((*("1", _INPUT) * n, ";" * (n + (bit == "0"))))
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
    return layout_fragments((*("1", _INPUT) * n, min(routes, key=len)))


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
    """Halt on a front entry 0 of a word of ``width``; empty the queue on a 1.

    No ``0x`` runs on an empty queue: the entry or the 1 it enqueues is in front.
    """
    tail = "00" * width + "01" + ";" * (width + 2) + "01;" * (width - 1) + ";"
    return "10" + ";" * (width - 1) + tail


def im_a_queue_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
