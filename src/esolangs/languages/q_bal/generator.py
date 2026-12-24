r"""Q-BAL Boolean program generator: shift the table integer by the row.

One attachment, run once: ``N/2^(in\w+...+in)|2->out``.  ``N`` is the
integer whose bit ``r`` is row ``r`` of the table read at the essential
inputs; each ``in`` pops one input line, weighted by its place in that row,
so the exponent is the row and ``|2`` keeps the answer bit.  A constant run
of 64 or more rows is written ``2^b-2^a`` (a zero run not at all), when
that is shorter than the literal.  An ignored
input is read as ``in\0``. A constant table prints ``0\(in+...+in)``,
or ``1+`` that; a table set only at row 0 is ``0^(...)``.
Projected parity uses ``(in+...+in)|2->out``, adding one for its
complement. Both forms read every input in source order.
A table symmetric in its essential inputs weights each ``in`` by one: the
exponent is the count of ones and ``N`` the ``m + 1`` answers by count
(majority at n=12: 1,295 -> 44 chars).  Inputs that interchange only
within classes share a weight, each class one digit of the exponent
(:func:`counted_lookup`).  A table that few signed sums of its inputs decide
is shifted by the sum less its least value (:func:`_signed`): a < b at n=12,
923 -> 82 chars.  Where the leading inputs leave two tables, their own
expression, bracketed, is the first input of the rest's, and so on down a
chain (:func:`_split`; three xored fifths: 311 -> 149 chars).

State walk (:mod:`.walk`).  A table that a machine of at most 127 states
answers races one step's line, queued once an input in ``;``
([ablations.state_machine]).

A sparse integer is shorter as signed powers of two, its non-adjacent
form ([ablations.signed_powers]): AND's is ``2^(T-1)``.
The complement's program under ``1-`` races, as ``-`` binds looser than
``|``: OR's ``2^T-2`` becomes ``1``, 43 -> 38 chars at n=5.

Complementing a common prefix can move the contrasting rows to the low end
of the packed integer. The shorter program wins.

Size:
    Worst-case Theta(T) characters. Symmetric tables take O(n) characters.
    n=4 parity: 20 chars, n=10 random 1847: 376 chars.
    At n=16 a constant half takes 9,993 chars against 19,847 random.

Decisions:
    The screening probe's decision tree (a relative branch ``; + k \ (in != 0)
    -> ;`` per node) emits 38,136 chars at n=10; the integer needs no branch.
    Every operator group here reads the same under the conventional order of
    operations, so the literal "^ \ / | + -" order is not load-bearing.
"""

from collections.abc import Iterable, Sequence

from esolangs.generation.algebraic import parity_bias
from esolangs.generation.helpers import constant_spans
from esolangs.generation.lookup import symmetric_outputs
from esolangs.generation.projection import (
    InputProjection,
    SplitLookup,
    WeightedLookup,
    background_prefixes,
    chained_lookups,
    counted_lookup,
    signed_sum,
)
from esolangs.generation.requests import GenerationRequest, project_inputs
from esolangs.languages.q_bal.walk import walked
from esolangs.runtime._program import Program
from esolangs.runtime.memory import format_integer

#: A constant run shorter than this saves fewer digits (0.3 a row) than
#: its ``2^b-2^a`` costs.
_LEAST_RUN = 64


def _number(table: str) -> str:
    """The table integer, its constant runs written as powers of two.

    A zero run is absent and a one run ``[a, b)`` is ``2^b-2^a``; each dense
    stretch between runs is its own literal times ``2^start``.  Subtractions
    come last, as ``-`` binds looser than ``+``.
    """
    plus: list[str] = []
    minus: list[str] = []
    done = 0
    for start, stop, bit in [*constant_spans(table, _LEAST_RUN), (len(table), 0, "0")]:
        if value := int(table[done:start][::-1] or "0", 2):
            literal = format_integer(value)
            plus.append(f"{literal}\\2^{done}" if done else literal)
        if bit == "1":
            plus.append(f"2^{stop}")
            minus.append(f"2^{start}" if start else "1")
        done = stop
    return f"({'+'.join(plus)}{''.join('-' + term for term in minus)})"


def _powers(value: int) -> str:
    """``value`` > 0 as signed powers of two, its non-adjacent form.

    Every ``+`` term precedes the ``-`` terms: ``-`` binds looser than ``+``.
    """
    # Digit i is bit i+1 of 3v less that of v; peeling digits off v instead
    # shifts a T-bit integer T times.
    tripled = 3 * value
    plus_bits = f"{(tripled & ~value) >> 1:b}"[::-1]
    minus_bits = f"{(value & ~tripled) >> 1:b}"[::-1]

    def word(k: int) -> str:
        return "1" if k == 0 else "2" if k == 1 else f"2^{k}"

    plus = [word(k) for k in reversed(range(len(plus_bits))) if plus_bits[k] == "1"]
    minus = [word(k) for k in reversed(range(len(minus_bits))) if minus_bits[k] == "1"]
    spelled = "+".join(plus) + "".join("-" + term for term in minus)
    return spelled if len(plus) + len(minus) == 1 else f"({spelled})"


def _emit(projection: InputProjection) -> str:
    n, kept, table = projection
    if not kept:
        # Zero is the product alone; one adds it to 1.
        lead = "" if table[0] == "0" else "1+"
        return f"{lead}0\\({'+'.join(['in'] * n)})->out"
    if (bias := parity_bias(table)) is not None:
        essential = set(kept)
        terms = ["in" if i in essential else "in\\0" for i in range(n)]
        if bias:
            terms.append("1")
        return f"({'+'.join(terms)})|2->out"
    weights = projection.weighted().weights
    row = _weighted(weights)
    best = _lookup(table, row)
    # ``-`` binds looser than ``|``: ``1-`` prints the complement's NOT.
    flip = str.maketrans("01", "10")
    best = min(best, "1-" + _lookup(table.translate(flip), row), key=len)
    counts = symmetric_outputs(table, len(kept))
    unit = tuple(int(weight > 0) for weight in weights)
    if counts is None and (classes := counted_lookup(projection.weighted())):
        # Interchangeable inputs share a weight: a class is one digit.
        unit, counts = classes
    if counts is not None:
        best = min(
            best,
            _lookup(counts, _weighted(unit)),
            "1-" + _lookup(counts.translate(flip), _weighted(unit)),
            key=len,
        )
    if (signed := signed_sum(table, len(kept))) is not None:
        weight = dict(zip(kept, signed.weights, strict=True))
        signs = tuple(weight.get(i, 0) for i in range(n))
        best = min(best, _summed(WeightedLookup(signs, signed.outputs)), key=len)
    for splits in chained_lookups(projection.weighted(), lambda one: len(_summed(one))):
        best = min(best, _split(splits), key=len)
    if walk := walked(table, n, tuple(kept)):
        best = min(best, walk, key=len)
    prefix = background_prefixes(table) if len(table) >= 256 else ()
    for mask, _ in prefix:
        shifted = "".join(table[row ^ mask] for row in range(len(table)))
        best = min(best, _lookup(shifted, _weighted(weights, mask)), key=len)
    return best


def _summed(lookup: WeightedLookup) -> str:
    """The shortest program reading ``lookup`` from its least sum or its greatest."""
    flip = str.maketrans("01", "10")
    found = []
    for table, weights in (
        (lookup.table, lookup.weights),
        (lookup.table[::-1], [-weight for weight in lookup.weights]),
    ):
        total = _signed(weights)
        found += [_lookup(table, total), "1-" + _lookup(table.translate(flip), total)]
    return min(found, key=len)


def _split(splits: list[SplitLookup]) -> str:
    """Each later lookup, its first ``in`` replaced by the value of those before.

    That ``in`` is evaluated before every other, so the inputs keep their order.
    """
    leads = [
        max(i for i, weight in enumerate(split.first.weights) if weight) + 1
        for split in splits
    ]
    weights = splits[0].first.weights
    value = _summed(splits[0].first._replace(weights=weights[: leads[0]]))
    for split, start, stop in zip(
        splits, leads, [*leads[1:], len(weights)], strict=True
    ):
        weights = (split.state, *split.second.weights[start:stop])
        rest = _summed(split.second._replace(weights=weights))
        value = rest.replace("in", f"({value.removesuffix('->out')})", 1)
    return value


def _weighted(weights: Iterable[int], mask: int = 0) -> str:
    """The sum of the inputs by weight, those whose weight is in ``mask`` negated."""
    terms = []
    for weight in weights:
        read = "(1-in)" if weight & mask else "in"
        terms.append(read if weight == 1 else f"{read}\\{weight}")
    return "+".join(terms)


def _signed(weights: Sequence[int]) -> str:
    """The sum less its least value; negative weights at the end follow one ``-``.

    ``-`` binds looser than ``+``, so ``a+63-b+c`` is ``a + 63 - (b + c)``.  A
    negative weight before a positive one reads its input as ``(1-in)``.
    """
    last = max((i for i, weight in enumerate(weights) if weight > 0), default=-1) + 1
    flat = "+".join(
        ("(1-in)" if w < 0 else "in") + ("" if abs(w) == 1 else f"\\{abs(w)}")
        for w in weights
    )
    if last == 0 or any(weight < 0 for weight in weights[:last]):
        return flat
    tail = [-weight for weight in weights[last:]]
    if not any(tail):
        return flat
    grouped = f"{_weighted(weights[:last])}+{sum(tail)}-{_weighted(tail)}"
    return min(flat, grouped, key=len)


def _lookup(table: str, exponent: str) -> str:
    value = int(table[::-1], 2)
    number = format_integer(value)
    for spelled in (_number(table), _powers(value) if value else number):
        if len(spelled) < len(number):
            number = spelled
    if number == "1":
        # Only row 0 is set: 0^row is 1 there and 0 elsewhere (0^0 = 1).
        return f"0^({exponent})->out"
    return f"{number}/2^({exponent})|2->out"


def q_bal_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return _emit(project_inputs(request.truth_table))
