"""im a queue Boolean program generator: a marker bit fires one word of the table.

Every input is enqueued first, so each stands at the front once.  An input of
weight ``w`` then enqueues ``w`` zeros if it is 1.  The first ``h`` inputs put
their row ``r`` in zeros before a marker 1, and one cell per row follows: ``0b``
for each of its ``g`` entries, then ``;``.  The marker is at the front in cell
``r`` alone, so only that word is enqueued, whole, at two characters an entry.

The word sits ``r`` places late.  Either cell ``j`` enqueues ``G - 1 - j``
zeros before its word, which cancels that, or a run of ``G - 1`` ones ahead of
the marker does: ``00;`` that often meets ``G - 1 - r`` of them.

The other inputs' zeros come before the word, stored backwards with a 0 behind
it, so ``g - 1`` removals leave its entry in front; ``01`` copies a 1 to the
end, and what is left is removed.  The 0s that start a word are left out: the
queue then runs dry early, and the last bit removed is a 0 all the same.

With ``h = 0`` the word is enqueued outright.  The complement's outright
program also races, its pick printing the entry's NOT
([ablations.negated_pick]): NAND costs what AND does.  The smallest split and way of
cancelling ships.  A symmetric table is ``h = 0`` with one entry per count and
every weight 1; inputs the table cannot tell apart otherwise share a weight
the same way, the word an entry per count a class.

Where the leading inputs leave only two tables, a first lookup runs before
the later inputs are enqueued and leaves their front its share of the second
lookup's zeros, which may split again (:func:`_halves`): ``f ^ g ^ h`` over
thirds is 583 chars at n=12, 1,553 as two.

A table few states answer also races a walk, one such lookup an input: the
state is zeros behind the input, the entries its successor's code
(:func:`_walk`): n=12 two adjacent ones 1,672 chars against 9,013.

Size:
    2T + 4g + 11G + O(n) chars with G = 2^floor((n-1)/2) rows of g = T/G;
    n=4 parity: 43 chars, n=8 random 1847: 727 chars,
    n=12 random 1847: 9,041 chars.
    Two halves cost the two tables' lengths, not their product: n=12 random
    xor halves 1,460 chars against 9,013.
"""

from collections.abc import Iterable, Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    chained_lookups,
    counted_lookups,
    essential_inputs,
    input_weights,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.im_a_queue.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_FLIP = str.maketrans("01", "10")


def im_a_queue(truth_table: str) -> str:
    """Return the template computing ``truth_table``."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    reads = ("1", _INPUT) * n
    if (bit := constant_output(truth_table)) is not None:
        return layout_fragments((*reads, "1" + bit + ";" * (n + 2)))
    plain = layout_fragments((*reads, _route(truth_table, n, negate=False)))
    flipped = truth_table.translate(_FLIP)
    negated = layout_fragments((*reads, _route(flipped, n, negate=True)))
    halves = [
        _halves(chain, n)
        for chain in chained_lookups(input_weights(truth_table, n), _price)
    ]
    walks = [] if (found := machine(truth_table)) is None else [_walk(found, n)]
    return min((plain, negated, *halves, *walks), key=lambda layout: len(layout.source))


def _walk(found: Machine, n: int) -> TemplateLayout:
    """Look the next state up at every input, ``b`` bits a state's code.

    The queue is the input, then ``2bs`` zeros in state ``s``.  The input
    adds ``b`` zeros and ``b - 1`` more make the index ``X``, its entry's
    last bit; :func:`_halves`' run of ``G`` ones and ``G - 1`` removals front
    bit ``X`` with ``G + 1`` bits left.  The next input is enqueued, each
    code bit enqueues its value in ``2b`` zeros behind it, and the rest are
    removed.  The last entries are answers: ``01`` copies a 1 to the end,
    where removing everything leaves it last, or else a padding 0.
    """
    states = len(found.moves[0])
    bits = max(1, (states - 1).bit_length())
    size = 2 * bits * states
    parts: list[str | InputSlot] = ["1", _INPUT]
    for stage in range(n):
        last = stage == n - 1
        table = ["0"] * size
        for state in range(states):
            for bit in (0, 1):
                if (to := found.moves[bit][state]) is None:
                    continue
                at = bits * (2 * state + bit) + bits - 1
                if last:
                    table[at] = "1" if found.answers[to] else "0"
                    continue
                for j in range(bits):
                    table[at - j] = "01"[to >> j & 1]
        code = "00" * bits + ";" + "10" * (bits - 1) + "11" * size
        code += "".join("1" + entry for entry in reversed(table))
        parts.append(code + "00;" * size + ";" * (size - 1))
        if last:
            parts.append("01" + ";" * (size + 3))
            continue
        out = "".join("00" * (2 * bits << j) + ";" for j in range(bits))
        parts += ["1", _INPUT, out + ";" * (size + 1 - bits)]
    return layout_fragments(tuple(parts))


def _price(lookup: WeightedLookup) -> int:
    """A weight is zeros enqueued, so a negative one cannot be written."""
    return len(lookup.table) if min(lookup.weights) >= 0 else 1 << 62


def _halves(chain: list[SplitLookup], n: int) -> TemplateLayout:
    """Look a bit up, then read it as zeros ahead of the next inputs'.

    A lookup's word follows a run of ``G`` ones, ``G`` its length.  ``00;``
    met ``G`` times eats the index's zeros and enqueues a zero for each of the
    ``G - index`` ones it meets, so ``G - 1`` removals front the entry with
    ``G + 1`` bits left whatever the index.  The next inputs go behind those,
    the entry enqueues its weight in zeros behind them, and the ``G + 1`` are
    removed.  Every lookup but the last leaves its bit so.
    """
    parts: list[str | InputSlot] = []
    done, drop = 0, ""
    for first, state, _ in chain:
        lead = max(i for i, weight in enumerate(first.weights) if weight) + 1
        entries = len(first.table)
        find = drop + _take(dict(enumerate(first.weights)), range(done, lead))
        find += "11" * entries + "".join("1" + bit for bit in reversed(first.table))
        find += "00;" * entries + ";" * (entries - 1)
        parts += [*("1", _INPUT) * (lead - done), find]
        done, drop = lead, "00" * state + ";" * (entries + 1)
    second = chain[-1].second
    weights = dict(enumerate(second.weights[done:]))
    flipped = second.table.translate(_FLIP)
    last = min(
        _outright(weights, n - done, second.table, negate=False),
        _outright(weights, n - done, flipped, negate=True),
        key=len,
    )
    return layout_fragments((*parts, *("1", _INPUT) * (n - done), drop + last))


def _route(truth_table: str, n: int, *, negate: bool) -> str:
    """Return all that follows the reads; ``negate`` prints the entry's NOT.

    A negated pick holds only outright: a split's marker run leaves bits
    where the front is read (n=3 00001110 row 4 read 0).
    """
    used = essential_inputs(truth_table, n)
    table = read_at(truth_table, used, n)
    if (counts := counted_outputs(table, len(used))) is not None:
        weights = dict.fromkeys(used, 1)
        return _outright(weights, n, counts, negate=negate)
    if negate:
        routes = [_body(table, used, n, 0, ones=False, negate=True)]
    else:
        splits = [(high, ones) for high in range(len(used)) for ones in (False, True)]
        high, ones = min(
            splits, key=lambda split: _cost(table, split[0], ones=split[1])
        )
        routes = [_body(table, used, n, high, ones=ones)]
    for classed in counted_lookups(WeightedLookup((1,) * len(used), table)):
        # Interchangeable inputs share a weight ([ablations.class_weights]).
        weights = dict(zip(used, classed.weights, strict=True))
        routes.append(_outright(weights, n, classed.table, negate=negate))
    return min(routes, key=len)


def _words(table: str, width: int, *, negate: bool = False) -> tuple[list[str], str]:
    """Return each row's word without the 0s it starts with, and what picks.

    Where a word is two short, some entry's removals just empty the queue.  The
    page leaves ``0x`` on an empty queue open, so a ``10`` goes before ``01``.
    A negated pick ends ``1100``, a 1 then a 0 if the front is 1, and pads
    nothing: a queue run dry halts on the word's first kept entry, always 1,
    entry 0 negated; ``10`` fronts a 0 if the removals empty it exactly.
    """
    words = [table[at : at + width] for at in range(0, len(table), width)]
    cut = [word.lstrip("0") for word in words]
    if negate:
        return cut, ";" * (width - 1) + "101100" + ";" * (max(map(len, cut)) + 4)
    guarded = sum(max(0, width - 1 - len(word)) for word in cut) > 1
    if not guarded:
        cut = [word.zfill(width - 1) for word in cut]
    guard = "10" if guarded else ""
    left = max(map(len, cut)) + 3 + guarded
    return cut, "10" + ";" * (width - 1) + guard + "01" + ";" * left


def _cost(table: str, high: int, *, ones: bool) -> tuple[int, int]:
    """Return what a split adds in characters, then in instructions."""
    rows, width = 1 << high, len(table) >> high
    words, pick = _words(table, width)
    pairs, removals = width + sum(map(len, words)), pick.count(";")
    if high:
        run = rows - 1 if ones else 0
        pairs += rows + 3 * run + (0 if ones else rows * (rows - 1) // 2)
        removals += rows + 2 * run
    size = 2 * pairs + removals + len(pick) - pick.count(";")
    return size, pairs + removals


def _body(
    table: str,
    used: Sequence[int],
    n: int,
    high: int,
    *,
    ones: bool,
    negate: bool = False,
) -> str:
    """Return all that follows the inputs, with ``high`` of them picking a row."""
    rows, width = 1 << high, len(table) >> high
    weights = {
        place: size >> depth + 1
        for size, places in ((rows, used[:high]), (width, used[high:]))
        for depth, place in enumerate(places)
    }
    if high == 0:
        return _outright(weights, n, table, negate=negate)
    split, (words, pick) = used[high], _words(table, width)
    run = rows - 1 if ones else 0
    body = _take(weights, range(split)) + "11" * run + "10" * run + "11"
    body += _take(weights, range(split, n)) + "00;" * run + ";" * run
    for left, word in zip(reversed(range(rows)), words, strict=True):
        zeros = 0 if ones else left
        body += "00" * zeros + "".join("0" + bit for bit in reversed(word)) + ";"
    return body + pick


def _outright(
    weights: dict[int, int], n: int, entries: str, *, negate: bool = False
) -> str:
    """Enqueue ``entries`` as one word, behind the inputs' zeros."""
    (word,), pick = _words(entries, len(entries), negate=negate)
    body = _take(weights, range(n))
    return body + "".join("1" + bit for bit in reversed(word)) + pick


def _take(weights: dict[int, int], places: Iterable[int]) -> str:
    """Remove each input, after its weight in zeros; an ignored one adds none."""
    return "".join("00" * weights.get(place, 0) + ";" for place in places)


def im_a_queue_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
