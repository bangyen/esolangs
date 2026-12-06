"""moar cheese :3 Boolean program generator: input bits filter a queued table.

The program enqueues the first essential bit, then the lookup bytes. Each
queued bit configures the next pass. The next input is enqueued behind
the table and reaches the front when that pass ends.

- Lookup: each byte holds two answers. A pass keeps one half, using
  doubling names to count dequeues. The final bit decodes the sole byte.
- Constant half: when the first essential bit's half is constant, only
  the other half is queued, then ``X``, which on that bit's side enqueues
  the constant and makes it re-enqueue itself.
- Constant quarter: the first bit's other half, then the second bit's
  other quarter on the quarter's side, then ``X``. On that side the
  first pass consumes Q/2 bytes and ``X`` dispatches the second bit,
  which on the quarter's side enqueues the constant as above.
- Symmetric tables: each 1 drops one popcount entry. A marker ends each
  pass, and the last pass keeps only the front byte.

Ignored input instructions run before dispatch and can redefine the byte
rules. The queued bit sets the rules again before any table byte runs.

Size:
    Two characters per table bit plus O(n) setup and passes: O(T);
    n=4 parity: 163 chars, n=10 random 1847: 2,352 chars;
    n=16 constant first quarter: 98,878 chars against 131,496 unfolded

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446.
"""

from collections.abc import Callable
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.projection import (
    WeightedLookup,
    input_weights,
    symmetric_lookup,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.generation.token_balance import balanced_token_width
from esolangs.generation.wrap import balance_score
from esolangs.languages.moar_cheese_3.descriptor import PAIR

_SLOT = InputSlot(1, PAIR)
#: Names the doubling dequeues may use: none of the fixed ones, ``$`` or
#: a parenthesis.
_POOL = [
    c
    for c in "abcdefghijklmopqrstuvwxzABCDEGHIJLNOPQRSTUVWXY456789"
    if c not in "nyFKMZ0123"
]

_PACKED = "0123"
_KEEP = " ".join(f"{c}(({c}))" for c in _PACKED)
_DROP = " ".join(f"{c}()" for c in _PACKED)
_BITS = "n(K F(Z)) y(Z F(K))"
_HALVE = f"K({_KEEP}) Z({_DROP}) {_BITS}"
_DECODE = "0((0)) 3((1)) n(1((0)) 2((1))) y(1((1)) 2((0)))"


def _enqueue(chars: str) -> str:
    return " ".join(f"({c})" for c in chars)


def _passes(
    weights: tuple[int, ...], head: list[str], each: Callable[[int], str], tail: str
) -> TemplateLayout:
    """Lay out the slots and passes, essential inputs in order.

    ``head`` holds the setup after the first essential slot.  Pass k runs
    ``()`` (the dispatch), the next essential slot and ``each(k)``.
    ``tail`` follows the last pass.
    """
    essential = [i for i, w in enumerate(weights) if w]
    parts: list[str | InputSlot] = []
    for _ in range(essential[0]):
        parts += [_SLOT, " "]
    parts += ["(", _SLOT, ") ", *head]
    for k, i in enumerate(essential):
        nxt = essential[k + 1] if k + 1 < len(essential) else len(weights)
        # Ignored inputs between this one and the next run before this
        # dispatch, which redefines whatever they define.
        for _ in range(i + 1, nxt):
            parts += [" ", _SLOT]
        parts.append(" ()")
        if k + 1 < len(essential):
            parts += [" (", _SLOT, ")"]
        parts.append(" " + each(k))
    parts.append(tail)
    return layout_fragments(parts)


def _lookup(
    lookup: WeightedLookup,
    lead: tuple[int, str] | None = None,
    quarter: tuple[int, int, str] | None = None,
) -> TemplateLayout:
    """Halve the packed queue and decode the last pair.

    ``lead`` is ``(side, digit)``: the first essential bit reading ``side``
    answers ``digit``, so only the other half is queued, then ``X``.  That
    bit's side drops the half; ``X`` then enqueues ``digit`` and makes it,
    ``K`` and ``Z`` re-enqueue it, so later passes cycle it.  Needs m >= 3:
    the last bit must be flushed before ``_DECODE`` redefines ``n``/``y``
    to set ``1``.
    """
    m = sum(bool(w) for w in lookup.weights)
    table = lookup.table
    packed = "".join(
        _PACKED[int(table[at : at + 2], 2)] for at in range(0, len(table), 2)
    )
    names = ["()", *_POOL[: max(0, m - 2)]]
    if quarter is not None:
        s, t, digit = quarter
        unit = names[m - 3]
        cycle = f"{digit}(({digit}))"
        answer = f"Z F(Z {unit}(())) X(({digit}) {cycle} K({cycle}) Z({cycle}) {_BITS})"
        keep = f"K F(Z {unit}(())) X({_BITS})"
        second = (keep, answer) if t else (answer, keep)
        match = f"Z F(K) X(n({second[0]}) y({second[1]}) (X))"
        miss = f"K F(Z) X({_BITS})"
        first = (miss, match) if s else (match, miss)
        head = [
            _enqueue(packed + "X"),
            f" K({_KEEP}) Z({_DROP}) X() n({first[0]}) y({first[1]})",
        ]
    elif lead is None:
        head = [_enqueue(packed), " " + (_HALVE if m > 1 else _DECODE)]
    else:
        side, digit = lead
        cycle = f"{digit}(({digit}))"
        answer = f"Z F() X(({digit}) {cycle} K({cycle}) Z({cycle}))"
        # Ignored inputs before the dispatch run these bodies too; each
        # sets the packed bytes, F and X, so the dispatched one wins.
        keep = "K F(Z) X()"
        bits = (keep, answer) if side else (answer, keep)
        head = [
            _enqueue(packed + "X"),
            f" K({_KEEP}) Z({_DROP}) X() n({bits[0]}) y({bits[1]})",
        ]
    head.extend(f" {b}({a} {a})" for a, b in pairwise(names))

    def stage(k: int) -> str:
        if k == m - 1:
            return "()"
        unit = names[m - 2 - k]
        if lead is not None and k == 0:
            return f"{unit} F () {_BITS}"
        if quarter is not None and k == 0:
            return f"{unit} F {names[m - 3]} ()"
        finish = " " + _DECODE if k == m - 2 else ""
        return f"{unit} F {unit}" + finish

    return _passes(lookup.weights, head, stage, "")


def _symmetric(lookup: WeightedLookup) -> TemplateLayout:
    """Each 1 drops the front byte; a last pass keeps only the front."""
    head = [
        _enqueue(lookup.table + "M"),
        " K(0((0) ()) 1((1) ())) M((M)) n(K) y(0(K ()) 1(K ()))",
    ]
    tail = " Z(0(()) 1(()) M()) 0((0) Z ()) 1((1) Z ()) ()"
    return _passes(lookup.weights, head, lambda _: "()", tail)


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    weighted = input_weights(truth_table, n)
    if not any(weighted.weights):
        bare: list[str | InputSlot] = [_SLOT, " "]
        return layout_fragments([*bare * n, f"({truth_table[0]})"])
    if (symmetric := symmetric_lookup(weighted)) is not None:
        return _symmetric(symmetric)
    candidates = [_lookup(weighted)]
    kept = [i for i, w in enumerate(weighted.weights) if w]
    table, half = weighted.table, len(weighted.table) // 2
    constant = constant_span_test(table)
    for side in range(2 if len(kept) >= 3 else 0):
        digit = table[side * half]
        # A trailing ignored input runs n or y after _DECODE, which
        # redefines 1, not 0.
        if constant(side * half, (side + 1) * half) and (
            digit == "0" or kept[-1] == n - 1
        ):
            rest = table[(1 - side) * half : (2 - side) * half]
            lookup = WeightedLookup(weighted.weights, rest)
            candidates.append(_lookup(lookup, (side, digit)))
    quarter = len(table) // 4
    halves = constant(0, half) or constant(half, 2 * half)
    for q in range(4 if len(kept) >= 3 and not halves else 0):
        digit = table[q * quarter]
        if constant(q * quarter, (q + 1) * quarter) and (
            digit == "0" or kept[-1] == n - 1
        ):
            s, t = divmod(q, 2)
            at = s * half + (1 - t) * quarter
            rest = table[(1 - s) * half : (2 - s) * half] + table[at : at + quarter]
            lookup = WeightedLookup(weighted.weights, rest)
            candidates.append(_lookup(lookup, quarter=(s, t, digit)))
    return min(candidates, key=lambda layout: len(layout.source))


def moar_cheese_3_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the template through the declared generation request interface."""
    return _layout(request.table)


def _fold(source: str, breaks: list[int], width: int) -> str:
    """Turn the last fitting separator of each over-wide line into a newline."""
    chars = list(source)
    start, last = 0, None
    for stop in [*breaks, len(source)]:
        if stop - start > width and last is not None:
            chars[last] = "\n"
            start = last + 1
        last = stop
    return "".join(chars)


def moar_cheese_3_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Fold at separators, or keep the line if that is squarer.

    A newline replaces a space one for one, so every slot keeps its offset;
    the space inside ``( )`` is a byte, not a separator.
    """
    layout = request.template_source()
    source = layout.source
    breaks = [
        i for i, c in enumerate(source) if c == " " and source[i - 1 : i + 2] != "( )"
    ]
    words = [
        source[a + 1 : b]
        for a, b in zip([-1, *breaks], [*breaks, len(source)], strict=True)
    ]
    width = balanced_token_width(words, " ")
    folded = TemplateLayout(_fold(source, breaks, width), layout.spans, layout.setters)
    return min(layout, folded, key=lambda candidate: balance_score(candidate.source))
