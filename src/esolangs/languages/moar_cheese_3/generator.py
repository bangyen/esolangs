"""moar cheese :3 Boolean program generator: input bits filter a queued table.

The program enqueues the first essential bit, then the lookup bytes. Each
queued bit configures the next pass. The next input is enqueued behind
the table and reaches the front when that pass ends.

- Lookup: each byte holds two answers, or four from nine inputs
  ([ablations.four_answers_a_byte]). A pass keeps one half, using doubling
  names to count dequeues. The next-to-last bit turns four answers into
  two, and the final bit decodes the sole byte.
- Constant half: when the first essential bit's half is constant, only
  the other half is queued, then ``X``, which on that bit's side enqueues
  the constant and makes it re-enqueue itself.
- Constant quarter: the first bit's other half, then the second bit's
  other quarter on the quarter's side, then ``X``. On that side the
  first pass consumes its bytes and ``X`` dispatches the second bit,
  which on the quarter's side enqueues the constant as above.
- Symmetric tables: each 1 drops one popcount entry. A marker ends each
  pass, and the last pass keeps only the front byte.

Ignored input instructions run before dispatch and can redefine the byte
rules. The queued bit sets the rules again before any table byte runs.

Size:
    One character per table bit plus O(n) setup and passes, two through
    n=8: O(T); n=4 parity: 163 chars, n=10 random 1847: 1,632 chars;
    n=16 constant first quarter: 50,030 chars against 66,264 unfolded

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446.
"""

from collections.abc import Callable
from itertools import pairwise
from typing import Any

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
#: Names the doubling dequeues may use: no queued byte and no fixed name.
_POOL = "ghijklmopqrstuvwxzABCDEGHIJLNOPQRSTUVWY"

_PACKED = "0123"
_BITS = "n(K F(Z)) y(Z F(K))"
_DECODE = "0((0)) 3((1)) n(1((0)) 2((1))) y(1((1)) 2((0)))"

#: Bytes holding four answers.  On the next-to-last bit each turns into the
#: ``_PACKED`` byte of its left or right pair, four names by themselves and
#: the others by a call to the one they share a pair with.
_QUAD = "0123456789abcdef"
_QUAD_LEFT = " ".join(
    f"{c}({_QUAD[v // 4 * 4]})" if v % 4 else f"{c}(({_PACKED[v // 4]}))"
    for v, c in enumerate(_QUAD)
)
_QUAD_RIGHT = " ".join(
    f"{c}({_QUAD[v % 4]})" if v > 3 else f"{c}(({_PACKED[v]}))"
    for v, c in enumerate(_QUAD)
)
_SPLIT = f"n({_QUAD_LEFT}) y({_QUAD_RIGHT})"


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
    *,
    quads: bool = False,
) -> TemplateLayout:
    """Halve the packed queue and decode the last pair.

    ``quads`` holds four answers a byte and splits the last one into a pair
    on the next-to-last bit; it needs two passes after any constant part.

    ``lead`` is ``(side, digit)``: the first essential bit reading ``side``
    answers ``digit``, so only the other half is queued, then ``X``.  That
    bit's side drops the half; ``X`` then enqueues ``digit``, or with ``quads``
    its pair, and makes it, ``K`` and ``Z`` re-enqueue it, so later passes
    cycle it.
    Needs m >= 3.
    """
    m = sum(bool(w) for w in lookup.weights)
    table = lookup.table
    size = 2 if quads else 1
    span = 1 << size
    codes = _QUAD if quads else _PACKED
    packed = "".join(
        codes[int(table[at : at + span], 2)] for at in range(0, len(table), span)
    )
    keep_all = " ".join(f"{c}(({c}))" for c in codes)
    drop_all = " ".join(f"{c}()" for c in codes)
    halve = f"K({keep_all}) Z({drop_all})"
    # With pairs the last pass drops the last bit, so a 1 stays itself; with
    # quads that bit is dispatched and decodes a pair.
    held_as = {"0": "0", "1": "3" if quads else "1"}
    names = ["()", *_POOL[: max(0, m - 1 - size)]]
    if quarter is not None:
        s, t, digit = quarter
        unit = names[m - 2 - size]
        held = held_as[digit]
        cycle = f"{held}(({held}))"
        answer = f"Z F(Z {unit}(())) X(({held}) {cycle} K({cycle}) Z({cycle}) {_BITS})"
        keep = f"K F(Z {unit}(())) X({_BITS})"
        second = (keep, answer) if t else (answer, keep)
        match = f"Z F(K) X(n({second[0]}) y({second[1]}) (X))"
        miss = f"K F(Z) X({_BITS})"
        first = (miss, match) if s else (match, miss)
        head = [
            _enqueue(packed + "X"),
            f" {halve} X() n({first[0]}) y({first[1]})",
        ]
    elif lead is None:
        head = [_enqueue(packed), f" {halve} {_BITS}" if m > 1 else " " + _DECODE]
    else:
        side, digit = lead
        held = held_as[digit]
        cycle = f"{held}(({held}))"
        answer = f"Z F() X(({held}) {cycle} K({cycle}) Z({cycle}))"
        # Ignored inputs before the dispatch run these bodies too; each
        # sets the packed bytes, F and X, so the dispatched one wins.
        keep = "K F(Z) X()"
        bits = (keep, answer) if side else (answer, keep)
        head = [
            _enqueue(packed + "X"),
            f" {halve} X() n({bits[0]}) y({bits[1]})",
        ]
    head.extend(f" {b}({a} {a})" for a, b in pairwise(names))

    def stage(k: int) -> str:
        if k == m - 1:
            return "()"
        unit = names[max(0, m - 1 - size - k)]
        if lead is not None and k == 0:
            return f"{unit} F () {_BITS}"
        if quarter is not None and k == 0:
            return f"{unit} F {names[m - 2 - size]} ()"
        if k == m - 2:
            # The last quad is a pair by now, so nothing is left to halve.
            return ("()" if quads else f"{unit} F {unit}") + " " + _DECODE
        return f"{unit} F {unit}" + (" " + _SPLIT if quads and k == m - 3 else "")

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
    table, half = weighted.table, len(weighted.table) // 2
    kept = [i for i, w in enumerate(weighted.weights) if w]
    # Each route with the essential inputs it needs: a constant part takes
    # one pass, or two, before any that splits or decodes.
    parts: list[tuple[WeightedLookup, dict[str, Any], str, int]] = [
        (weighted, {}, "0", 1)
    ]
    constant = constant_span_test(table)
    for side in range(2):
        if constant(side * half, (side + 1) * half):
            rest = table[(1 - side) * half : (2 - side) * half]
            lookup = WeightedLookup(weighted.weights, rest)
            digit = table[side * half]
            parts.append((lookup, {"lead": (side, digit)}, digit, 3))
    quarter = len(table) // 4
    for q in range(4 if len(parts) == 1 and len(kept) >= 4 else 0):
        if constant(q * quarter, (q + 1) * quarter):
            s, t = divmod(q, 2)
            at = s * half + (1 - t) * quarter
            rest = table[(1 - s) * half : (2 - s) * half] + table[at : at + quarter]
            lookup = WeightedLookup(weighted.weights, rest)
            digit = table[q * quarter]
            parts.append((lookup, {"quarter": (s, t, digit)}, digit, 4))
    # A held 1 is redefined by an ignored input: of pairs after ``_DECODE``,
    # of quads between the last two bits, after ``_SPLIT``.
    ones = (kept[-1] == n - 1, len(kept) > 1 and kept[-1] == kept[-2] + 1)
    candidates = [
        _lookup(lookup, quads=quads, **part)
        for lookup, part, digit, least in parts
        for quads in (False, True)
        if len(kept) >= (max(3, least + 1) if quads else least)
        and (digit == "0" or ones[quads])
    ]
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
