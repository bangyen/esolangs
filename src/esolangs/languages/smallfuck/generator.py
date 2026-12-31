"""Smallfuck Boolean programs: a pointer walk or a loop over states.

The input is the starting tape, input i on cell i.  A pointer walk turns each
input into ``>`` steps: a weighed input's loop carries the later inputs right
by its weight and the pointer steps past it, so the pointer stops at a cell
past the row's index, and a leftward walk leaves that index's answer on cell
0, where running off the left end leaves the pointer (:func:`_walked_back`).
The weights are the row's, or a sum's a few of which decide the table: a
symmetric table tallies its ones beside the input (:func:`_tallied`).  The
last inputs may instead branch to a walk each (:func:`_branching`).
Where few states read the inputs one at a time, a loop
walks them (:mod:`.walk`): n=12 two adjacent ones 916 -> 217 chars
(2026-12-26), 238 since it clears its marks and answers on cell 0.

Size:
    O(T) dense, near 3.6 chars a row; n=10 random 1847: 3,571 chars, n=10
    parity: 215 chars, n=10 and: 205 chars. Constants: zero 5n - 2; one
    5n - 1.

Decisions:
    Every cell but the answer ends 0, so a program's tape takes one value an
    answer (2026-12-29): a step clears its flag, an ignored input's ``[*]``
    clears it in place, a flagged arm clears its flag on entry and ends in
    ``<``, and the walk past the answers is raced three ways (:data:`_WALKS`).
    A painting walk clears each paint behind it with ``>*<``; a marking walk
    sets cell 0 first and clears it with ``[*]`` at each 0 answer, which
    leaves every other cell blank.  Tried: painted alone, 1.79 / 1.91 / 1.94 /
    1.97 times the old random tables at n=8 / 10 / 12 / 14; with the marking
    walk raced, 1.57 / 1.65 / 1.66 / 1.67, and 1.32 / 1.31 / 1.33 over the 12
    tables at n=8 / 10 / 12.
"""

from collections.abc import Sequence

from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    signed_sums,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest, TruthTable
from esolangs.generation.template import (
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.wrap import TokenWrapper
from esolangs.languages.smallfuck.walk import walk

_WRAPPER = TokenWrapper(r"[\s\S]")


def smallfuck(truth_table: str, width: int | None = None) -> str:
    """Return a Smallfuck template that halts with the pointer on the answer."""
    return _layout(TruthTable(truth_table), width).source


#: A tally kept beside the input read when every weight is 1 (a route,
#: tests/plain.py ROUTES).
_COUNT = True


def _layout(table: TruthTable, width: int | None) -> TemplateLayout:
    n = table.arity
    used = essential_inputs(table.bits, n)
    lookup = input_weights(table.bits, n, essential=used)
    # The heaviest input last: an input carries those after it, so the light
    # ones, read first, carry the most.
    plain = _mirrored(lookup)
    sums = (plain, *signed_sums(lookup))
    layouts = [_tallied(each, walk) for each in sums for walk in _WALKS]
    others = _branching(lookup), walk(table.bits, n, used)
    layouts += [layout for layout in others if layout is not None]
    natural = min(layouts, key=lambda layout: len(layout.source))
    if width is None or width <= 0:
        return natural
    return _WRAPPER.wrap_template(natural, width)


def _branching(lookup: WeightedLookup) -> TemplateLayout | None:
    """Return the shortest walk where some last inputs branch, or None without any.

    The last input is the heaviest, so an arm holds the rows of its inputs' values.
    One more input halves the steps and doubles the arms, so the first that does
    not shorten the program ends the search.
    """
    index = _mirrored(lookup)
    n = len(lookup.table).bit_length() - 1
    best = None
    for branched in range(1, n + 1):
        layout = min(
            (_walked_back(index, branched, walk) for walk in _WALKS),
            key=lambda each: len(each.source),
        )
        if best and len(layout.source) >= len(best.source):
            break
        best = layout
    return best


def _mirrored(lookup: WeightedLookup) -> SignedSum:
    """Return ``lookup`` indexed with the last input heaviest."""
    weights, table = lookup
    n = len(table).bit_length() - 1
    mirrored = [weight and len(table) // (2 * weight) for weight in weights]
    rows = [int(f"{row:0{n}b}"[::-1], 2) for row in range(1 << n)]
    return SignedSum(tuple(mirrored), 0, "".join(table[row] for row in rows))


def _walked_back(
    lookup: SignedSum, branched: int, walk: str = "paint"
) -> TemplateLayout:
    """Return the layout whose pointer stops at the row's index in ``lookup``.

    The inputs are the tape's first cells.  Each weighed one, read in turn,
    steps the pointer its weight when set (a negative weight when clear),
    carrying the inputs not yet read the same way, so the next is always one
    cell on; an ignored input is cleared first and its cell stepped over.
    Walking left from the stop, the index's answer is the one painted on cell
    0, and running off the left end halts with the pointer there.

    The last ``branched`` inputs are not stepped.  They stand side by side
    from the stop on, and each picks the arm that walks past its own answers.
    """
    weights, _, table = lookup
    n = len(weights)
    live = [i for i, weight in enumerate(weights) if weight]
    if not live:
        # Clear every input; the one answer is set on cell 0.
        return layout_fragments(
            ["[*]>" * (n - 1) + "[*]" + "<" * (n - 1) + "*" * int(table)]
        )
    cut = live[-branched] if branched else n
    # Cell 0 is the answer, where the left-end halt leaves the pointer.  A
    # walk over a set cell 0 moves the inputs one cell right to set it first,
    # as does one whose first input branches, which a stop on cell 0 would skip.
    shift = int(walk != "paint" or not cut)
    parts: list[TemplateToken] = [_prepared(weights, shift, mark=walk != "paint")]
    for i in range(cut):
        weight = weights[i]
        if weight:
            later = [j - i for j in live if j > i]
            flip = "*" * (weight < 0)
            parts.append(f"{flip}[*{_carried(later, abs(weight))}]")
        parts.append(">")
    # The stop is cell ``shift + cut`` plus the index; the walk's base was 1.
    parts.append(">" * (n - cut - 1))
    parts.append(_arms(weights[cut:], table, walk, shift + cut - 1))
    return layout_fragments(parts)


def _tallied(lookup: SignedSum, walk: str = "paint") -> TemplateLayout:
    """Return the layout counting the index in ones past the inputs, then walking it.

    Cell n parts the inputs from a run of ones on cell n + 1 on.  Each set
    input (each clear one, for a negative weight) is cleared, appends its
    weight's ones at the run's end and comes back over them to cell n, the
    first clear cell left of the run.  ``[*>]`` then clears the run and stops
    on its end, the row's index past cell n + 1, which no other input moves:
    an input costs the walk out and back, not a carry of every later one.
    """
    weights, _, table = lookup
    n = len(weights)
    if not any(weights):
        return _walked_back(lookup, 0, walk)
    if _COUNT and all(abs(weight) < 2 for weight in weights):
        return _counted(lookup, walk)
    parts: list[TemplateToken] = [_prepared(weights, 0, mark=False)]
    at = 0
    for i, weight in enumerate(weights):
        if not weight:
            continue
        flip = "*" * (weight < 0)
        ones = "*>" * (abs(weight) - 1) + "*"
        out, back = ">" * (n + 1 - i), "<" * (n - i)
        parts += [_go(at, i), f"{flip}[*{out}[>]{ones}[<]{back}]"]
        at = i
    if walk != "paint":
        parts += [_go(at, 0), "*"]
        at = 0
    parts += [_go(at, n + 1), "[*>]", _walked(table, walk, n)]
    return layout_fragments(parts)


def _counted(lookup: SignedSum, walk: str = "paint") -> TemplateLayout:
    """Return the tally of inputs that each weigh 1 or -1, read last first.

    The run of ones starts ``gap`` cells right of the input read, the cells
    between clear.  Every input sets the cell before the run, which moves its
    start one closer and adds one; an input that does not count (clear, or set
    for -1) is cleared and clears the run's last cell, coming back over the
    run to the clear cell before it.  So each input costs some 18 commands,
    not a walk to the run: AND at n=12, 331 -> about 220.
    """
    weights, _, table = lookup
    live = [i for i, weight in enumerate(weights) if weight]
    parts: list[TemplateToken] = [_prepared(weights, 0, mark=False), _go(0, live[-1])]
    gap = 1
    for at, i in enumerate(reversed(live)):
        nxt = live[-2 - at] if at < len(live) - 1 else None
        out, back = ">" * gap, "<" * gap
        flip = "*" * (weights[i] > 0)
        parts.append(f"{out}*{back}{flip}[*{out}[>]<*<[<]{'<' * (gap - 1)}]")
        if nxt is not None:
            # The run now starts on cell i + gap; the next sets the one before.
            parts.append("<" * (i - nxt))
            gap = i + gap - 1 - nxt
    first = live[0]
    if walk != "paint":
        parts += [_go(first, 0), "*", _go(0, first)]
    start = first + gap
    parts += [_go(first, start), "[*>]", _walked(table, walk, start - 1)]
    return layout_fragments(parts)


def _prepared(weights: Sequence[int], shift: int, *, mark: bool) -> str:
    """Return the pass clearing ignored inputs and moving the rest ``shift`` right.

    It works from the last cell it changes back to cell 0, so a moved input
    lands on one already moved or cleared, sets cell 0 for a ``mark``ed walk,
    and ends on the first input.
    """
    last = max(
        (i for i, weight in enumerate(weights) if shift or not weight), default=-1
    )
    if last < 0:
        return "*" * mark + ">" * shift
    steps = ">" * last
    for i in range(last, -1, -1):
        if not weights[i]:
            steps += "[*]"
        elif shift:
            steps += "[*>*<]"
        steps += "<" * (i > 0)
    return steps + "*" * mark + ">" * shift


def _carried(later: Sequence[int], weight: int) -> str:
    """Return the step of ``weight`` that carries the inputs ``later`` cells on.

    The farthest moves first, onto a cell already moved or never used; the
    pointer then lands ``weight`` on, on a cell left clear.
    """
    steps, at = "", 0
    for offset in sorted(later, reverse=True):
        steps += _go(at, offset) + "[*" + ">" * weight + "*" + "<" * weight + "]"
        at = offset
    return steps + _go(at, weight)


def _go(at: int, to: int) -> str:
    return ">" * (to - at) if to >= at else "<" * (at - to)


#: The walks past the answers, raced: painted, painted flipped over a set
#: cell 0, or clearing a set cell 0 at each 0 (:func:`_walked`).
_WALKS = ("paint", "flip", "mark")


def _walked(table: str, walk: str, pad: int = 0) -> str:
    """Return the walk past ``table`` leftward that leaves cell 0 the only one set.

    A painting step paints the cell it reaches, then clears the one it left,
    whose paint it knows; ``flip`` paints the flipped answers over a set cell
    0.  A ``mark`` step clears the cell it reaches at a 0 answer: only cell 0,
    set first, is ever set, so the others stay blank.
    """
    # ``pad`` cells nearest the stop are no row's: a filler neither paints nor
    # clears, since cell 0 is never one of them.
    table = ("0" if walk == "paint" else "1") * pad + table
    if walk == "mark":
        return "".join("<" + "[*]" * (bit == "0") for bit in table)
    steps, behind = "", 0
    for bit in table:
        paint = int(bit) ^ (walk == "flip")
        steps += "<" + "*" * paint + ">*<" * behind
        behind = paint
    return steps


def _arms(tail: Sequence[int], table: str, walk: str, pad: int = 0) -> str:
    """Return the walks past ``table``, from the last flag of ``tail``.

    A walk goes on off the left end, so the arm of a set flag halts in it: it
    clears the flag on entering, and a ``<`` before its ``]`` walks its last
    row off too.  A walk ends on cell 0 only at the last answer, its row's;
    the arm the program ends with stops there.  An ignored input's flag is
    cleared where it stands.
    """
    if not tail:
        return _walked(table, walk, pad)
    *rest, weight = tail
    back = "<" * bool(rest)
    if not weight:
        return "[*]" + back + _arms(rest, table, walk, pad)
    size = abs(weight)
    least, most = table[:-size], table[size:]
    clear, flagged = (least, most) if weight > 0 else (most, least)
    inner = _arms(rest, flagged, walk, pad)
    return f"[*{back}{inner}<]{back}{_arms(rest, clear, walk, pad)}"


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare commands after removing layout newlines."""
    return template.replace("\n", "") == plain.replace("\n", "")


def smallfuck_request(request: GenerationRequest) -> str:
    """Emit source through the declared generation request interface."""
    return _layout(request.truth_table, request.width).source


def smallfuck_balance_request(request: BalanceRequest) -> str:
    """Compare the single line with its balanced fit."""
    return _WRAPPER.balance_template(TemplateLayout(request.text_source(), ())).source
