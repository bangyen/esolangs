"""moar cheese :3 Boolean program generator: input bits filter a queued table.

The program enqueues the first essential bit, then the lookup bytes. Each
queued bit configures the next pass. The next input is enqueued behind
the table and reaches the front when that pass ends.

- Lookup: each byte holds two answers. ``K`` makes a byte's call enqueue
  it, so the table is calls, with a name for each run of three bytes that
  occurs three times ([ablations.shared_runs]). A pass keeps one half,
  using doubling names to count dequeues, and the final bit decodes the
  sole byte.
- Constant half: when the first essential bit's half is constant, only
  the other half is queued, then ``X``, which on that bit's side enqueues
  the constant and makes it re-enqueue itself.
- Constant quarter: the first bit's other half, then the second bit's
  other quarter on the quarter's side, then ``X``. On that side the
  first pass consumes its bytes and ``X`` dispatches the second bit,
  which on the quarter's side enqueues the constant as above.
- Weighted counts: inputs the table cannot tell apart share a weight, a 1
  dropping that many entries of a count a class. A marker ends each pass,
  and the last pass keeps only the front byte.  A negative weight drops on a
  0, the two bodies trading places.
- States: an input's call sets what the next one's does, so a small state
  machine's states are names, or are written where they are entered
  (:func:`_states`).  Two adjacent ones: 65 chars at n=12, against 1,601.
  Two numbers' bits come in step, the first's from the queue: a < b
  775 -> 123 chars.
- Two tables: where the leading inputs leave only two, one program's answer
  becomes the byte of a second's first input.

Ignored input instructions run before dispatch and can redefine the byte
rules. The queued bit sets the rules again before any table byte runs.

Size:
    A third of a character per table bit plus O(n) setup and passes, one
    through n=9: O(T); n=4 parity: 51 chars, n=10 random 1847: 1,084
    chars; n=16 constant first quarter: 17,536 chars against 22,850
    unfolded
    First half's count above the second's, twelve inputs: 1,858 -> 299 chars.

Decisions:
    The screening probe's tree, which redefines the dispatch at each node,
    emitted 846 characters at n=6 against 446.
"""

from collections import Counter
from collections.abc import Callable
from itertools import pairwise
from typing import Any

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_lookups,
    split_tables,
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

#: Names for three bytes each, set before the table.  ``_POOL`` comes last, as
#: the doublings redefine it, and ``$`` is the template's placeholder.
_TRIPLES = (
    "".join(
        c for c in map(chr, range(33, 127)) if c not in "$()FKXZny" + _PACKED + _POOL
    )
    + _POOL[::-1]
)


#: Names for states: all but the inputs' and the answers' own calls.
_STATE_NAMES = "".join(c for c in map(chr, range(33, 127)) if c not in "$()nyo01")
#: The most states tried.  Most are written inline, so more than have names.
_STATES = 127


def _queue(table: str) -> str:
    """Enqueue two answers a byte, as calls while ``K`` re-enqueues each.

    Six answers share a name once they occur three times: the definition costs
    nine characters and a use saves four.  81 names hold all 64 values.
    """
    codes = [_PACKED[int(table[at : at + 2], 2)] for at in range(0, len(table), 2)]
    runs = [" ".join(codes[at : at + 3]) for at in range(0, len(codes), 3)]
    shared = [run for run, uses in Counter(runs).items() if uses > 2 and len(run) == 5]
    names = dict(zip(shared, _TRIPLES, strict=False))
    defined = "".join(f"{name}({run}) " for run, name in names.items())
    return f"{defined}K " + " ".join(names.get(run, run) for run in runs)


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
    ``K`` and ``Z`` re-enqueue it, so later passes cycle it.
    Needs m >= 3.
    """
    m = sum(bool(w) for w in lookup.weights)
    keep_all = " ".join(f"{c}(({c}))" for c in _PACKED)
    drop_all = " ".join(f"{c}()" for c in _PACKED)
    setup = f"K({keep_all}) Z({drop_all}) {_queue(lookup.table)}"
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
            f"{setup} (X)",
            f" X() n({first[0]}) y({first[1]})",
        ]
    elif lead is None:
        head = (
            [f"{setup} {_BITS}"]
            if m > 1
            else [f"({_PACKED[int(lookup.table, 2)]}) {_DECODE}"]
        )
    else:
        side, digit = lead
        cycle = f"{digit}(({digit}))"
        answer = f"Z F() X(({digit}) {cycle} K({cycle}) Z({cycle}))"
        # Ignored inputs before the dispatch run these bodies too; each
        # sets the packed bytes, F and X, so the dispatched one wins.
        keep = "K F(Z) X()"
        bits = (keep, answer) if side else (answer, keep)
        head = [
            f"{setup} (X)",
            f" X() n({bits[0]}) y({bits[1]})",
        ]
    head.extend(f" {b}({a} {a})" for a, b in pairwise(names))

    def stage(k: int) -> str:
        if k == m - 1:
            return "()"
        unit = names[max(0, m - 2 - k)]
        if lead is not None and k == 0:
            return f"{unit} F () {_BITS}"
        if quarter is not None and k == 0:
            return f"{unit} F {names[m - 3]} ()"
        return f"{unit} F {unit}" + (" " + _DECODE if k == m - 2 else "")

    return _passes(lookup.weights, head, stage, "")


def _symmetric(lookup: WeightedLookup) -> TemplateLayout:
    """Each 1 drops its weight in front bytes; a last pass keeps only the front.

    A weight past 1 is spent by that many dispatches before the pass, which
    drop the bytes on a 1 and re-enqueue them on a 0, so an ignored input
    still only redefines.  A repeated weight's dispatches get a name.  A
    negative weight drops on a 0: ``n`` and ``y`` trade bodies where the sign
    turns.
    """
    weights = lookup.weights
    essential = [weight for weight in weights if weight]
    head = [
        _enqueue(lookup.table + "M"),
        " K(0((0) ()) 1((1) ())) M((M)) ",
    ]
    tail = " Z(0(()) 1(()) M()) 0((0) Z ()) 1((1) Z ()) ()"
    sizes = [abs(weight) for weight in essential]
    unit = max(sizes) == 1
    keep, drop = ("K", "0(K ()) 1(K ())") if unit else ("0((0)) 1((1))", "0() 1()")
    signs = [weight < 0 for weight in essential]

    def bodies(k: int) -> str:
        return f"n({drop}) y({keep})" if signs[k] else f"n({keep}) y({drop})"

    def turned(k: int) -> str:
        """The next input's bodies, where its sign differs."""
        turns = k + 1 < len(signs) and signs[k] != signs[k + 1]
        return " " + bodies(k + 1) if turns else ""

    head.append(bodies(0))
    if unit:
        return _passes(weights, head, lambda k: "()" + turned(k), tail)
    spent = {}
    for name, weight in zip(_POOL, sorted({*sizes}), strict=False):
        spent[weight] = " ".join(["()"] * weight)
        uses = sizes.count(weight)
        if (uses - 1) * len(spent[weight]) > uses + 3:
            head.append(f" {name}({spent[weight]})")
            spent[weight] = name
    return _passes(weights, head, lambda k: f"{spent[sizes[k]]} K ()" + turned(k), tail)


def _length(layout: TemplateLayout) -> int:
    return len(layout.source)


def _layout(truth_table: str) -> TemplateLayout:
    return min([_queued(truth_table), *_walks(truth_table)], key=_length)


def _states(found: Machine) -> tuple[str, str] | None:
    """Return the named states' definitions and the start's code.

    A state sets what the next input does, ``n`` and ``y``, and what ``o``
    prints if none comes, but for what every state before it has set alike.
    One reached from a single place is written there and needs no name.
    """
    sets = [
        {
            name: value
            for name, value in zip("nyo", state, strict=True)
            if value is not None
        }
        for state in zip(*found.moves, found.answers, strict=True)
    ]
    before: list[list[dict[str, int]]] = [[] for _ in sets]
    before[found.start].append({})
    for state in sets:
        for name in "ny":
            if name in state:
                before[state[name]].append(state)
    codes = [
        {
            name: value
            for name, value in state.items()
            if any(earlier.get(name) != value for earlier in entered)
        }
        for state, entered in zip(sets, before, strict=True)
    ]
    uses = Counter(code[name] for code in codes for name in "ny" if name in code)
    uses[found.start] += 1
    shared = [state for state, count in sorted(uses.items()) if count > 1]
    if len(shared) > len(_STATE_NAMES):
        return None
    names = dict(zip(shared, _STATE_NAMES, strict=False))

    def body(state: int) -> str:
        return " ".join(
            f"o(({int(value)}))" if name == "o" else f"{name}({entry(value)})"
            for name, value in codes[state].items()
        )

    def entry(state: int) -> str:
        return names.get(state) or body(state)

    defined = "".join(f"{name}({body(state)}) " for state, name in names.items())
    return defined, entry(found.start)


def _walks(truth_table: str, *, fed: bool = False) -> list[TemplateLayout]:
    """Run a small state machine over the inputs, each a call (:func:`_states`).

    An ignored input between two that count moves the machine like any other,
    or waits in the queue until ``n`` and ``y`` do nothing.  ``fed`` takes the
    first input, which must count, from the queue.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if not kept:
        return []
    span = list(range(kept[0], kept[-1] + 1))
    layouts = []
    for moved in [span] if kept == span else [span, kept]:
        found = machine(read_at(truth_table, moved, n), _STATES)
        if found is None or (states := _states(found)) is None:
            continue
        defined, start = states
        parts: list[str | InputSlot] = []
        for _ in range(kept[0]):
            parts += [_SLOT, " "]
        parts += [defined, start]
        for i in span:
            if fed and i == 0:
                parts.append(" ()")
            else:
                parts += [" ", _SLOT] if i in moved else [" (", _SLOT, ")"]
        if waiting := len(span) - len(moved):
            parts.append(" n() y()" + " ()" * waiting)
        parts.append(" o")
        # Past the answer a call only sets what no input reads.
        for _ in range(kept[-1] + 1, n):
            parts += [" ", _SLOT]
        layouts.append(layout_fragments(parts))
    if n % 2 == 0 and len(kept) == n and not fed:
        # Two numbers' bits in step: the first's wait in the queue.
        _, step, *_ = named_orders(range(n))
        found = machine(read_at(truth_table, step, n), _STATES)
        if found is not None and (states := _states(found)) is not None:
            parts = ["(", _SLOT, ") "] * (n // 2)
            parts += [*states, *(" () ", _SLOT) * (n // 2), " o"]
            layouts.append(layout_fragments(parts))
    return layouts


def _queued(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    weighted = input_weights(truth_table, n)
    if not any(weighted.weights):
        bare: list[str | InputSlot] = [_SLOT, " "]
        return layout_fragments([*bare * n, f"({truth_table[0]})"])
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
    # An ignored input after ``_DECODE`` redefines a held 1.
    candidates = [
        _lookup(lookup, **part)
        for lookup, part, digit, least in parts
        if len(kept) >= least and (digit == "0" or kept[-1] == n - 1)
    ]
    # Interchangeable inputs share a weight.
    if (classed := counted_lookup(weighted)) is not None:
        candidates.append(_symmetric(classed))
    candidates += [
        _symmetric(signed)
        for signed in signed_lookups(weighted)
        if len({*map(abs, signed.weights)}) <= len(_POOL)
    ]
    return min(candidates, key=lambda layout: len(layout.source))


def _joined(
    first: TemplateLayout, between: str, second: TemplateLayout, opening: int = 0
) -> TemplateLayout:
    """Put ``second``, from ``opening`` on, after ``first`` and ``between``."""
    spans = [span for span in second.spans if span[0] >= opening]
    offset = len(first.source) + len(between) - opening
    return TemplateLayout(
        first.source + between + second.source[opening:],
        (*first.spans, *((a + offset, b + offset) for a, b in spans)),
        (*first.setters, *second.setters[len(second.spans) - len(spans) :]),
    )


def _splits(bit: str, rest: str) -> list[TemplateLayout]:
    """Queue the table ``bit``'s answer as ``rest``'s first input.

    An answer is the sole byte left, so one more call turns it into the
    input's byte (:func:`~esolangs.generation.projection.split_tables`), or
    makes the input's own call where ``rest`` is walked.
    """
    first, second = _layout(bit), _queued(rest)
    zero, one = PAIR
    # ``rest`` opens on its first slot, in parentheses.
    opening = second.spans[0][1] + 2
    turned = _joined(first, f" 0(({zero})) 1(({one})) () ", second, opening)
    called = f" 0({zero}) 1({one}) "
    return [
        turned,
        *(_joined(first, called, walk) for walk in _walks(rest, fed=True)),
    ]


def moar_cheese_3_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the template through the declared generation request interface."""
    n = _validate_truth_table(request.table)
    layouts = [_layout(request.table)]
    for _, bit, rest in split_tables(request.table, n):
        layouts += _splits(bit, rest)
    return min(layouts, key=_length)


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
