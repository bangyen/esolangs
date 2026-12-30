"""Smallfuck Boolean templates: a pointer walk or a loop over states.

Every slot is one character, ``*`` or a no-op, on the cell under the
pointer.  A pointer walk follows each with ``[>]``, as many ``>`` as the
input weighs, so the pointer stops at a cell past the row's index and a
leftward walk paints that index's answer onto cell 0, where running off the
left end leaves the pointer (:func:`_walked_back`).  The weights are the
row's, or a sum's a few of which decide the table: a symmetric table indexes
by its count of ones.  The last inputs may instead branch to a walk each
(:func:`_branching`).
Where few states read the inputs one at a time, a loop
walks them (:mod:`.walk`): n=12 two adjacent ones 916 -> 217 chars
(2026-12-26), 220 since the pointer returns to the answer.

Size:
    O(T) dense, near 1.5 chars a row; n=10 random 1847: 1,669 chars, n=10
    parity: 57 chars, n=10 and: 53 chars. Constants: zero n + 1; one n + 2.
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
from esolangs.languages.smallfuck.walk import SLOT, walk

_WRAPPER = TokenWrapper(r"[\s\S]")


def smallfuck(truth_table: str, width: int | None = None) -> str:
    """Return a Smallfuck template that halts with the pointer on the answer."""
    return _layout(TruthTable(truth_table), width).source


def _layout(table: TruthTable, width: int | None) -> TemplateLayout:
    n = table.arity
    used = essential_inputs(table.bits, n)
    lookup = input_weights(table.bits, n, essential=used)
    plain = SignedSum(lookup.weights, 0, lookup.table)
    layouts = [_walked_back(each, 0) for each in (plain, *signed_sums(lookup))]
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
    weights, table = lookup
    n = len(table).bit_length() - 1
    mirrored = [weight and len(table) // (2 * weight) for weight in weights]
    rows = [int(f"{row:0{n}b}"[::-1], 2) for row in range(1 << n)]
    index = SignedSum(tuple(mirrored), 0, "".join(table[row] for row in rows))
    best = None
    for branched in range(1, n + 1):
        layout = _walked_back(index, branched)
        if best and len(layout.source) >= len(best.source):
            break
        best = layout
    return best


def _walked_back(lookup: SignedSum, branched: int) -> TemplateLayout:
    """Return the layout whose pointer stops at the row's index in ``lookup``.

    A set slot's ``[>]`` steps its weight and leaves the flag behind, at
    cell 1 or above; an ignored input's flag is stepped over, or stays on
    cell 1 before the first weighed one.  A negative weight flips the flag
    first, so a clear slot steps it.  Walking left from the stop, the
    index's answer is the one painted on cell 0, and running off the left
    end halts with the pointer there.

    The last ``branched`` inputs are not stepped.  Their flags stand side by side
    from the stop on, and each picks the arm that walks past its own answers.
    """
    weights, _, table = lookup
    live = [i for i, weight in enumerate(weights) if weight]
    if not live:
        # A constant leaves no flag, so its one answer is painted on cell 1,
        # where the pointer rests.  A zero at n=1 pads with ``>`` to two
        # characters: the tape is one cell a character.
        paint = ">*" if int(table) else ">" * max(1, 2 - len(weights))
        return layout_fragments([*(SLOT,) * len(weights), paint])
    cut = live[-branched] if branched else len(weights)
    stepped, tail = weights[live[0] : cut], weights[cut:]
    # Cell 0 is the answer, where the left-end halt leaves the pointer; ignored
    # leading slots flag cell 1, one more ``<`` of lead walks past it.
    parts: list[TemplateToken] = [">", *(SLOT,) * live[0], ">"] if live[0] else [">"]
    for weight in stepped:
        flip = "*" * (weight < 0)
        parts += [SLOT, f"{flip}[{'>' * abs(weight)}]" if weight else ">"]
    for at in range(len(tail)):
        parts += [">" * (at > 0), SLOT]
    parts.append(_arms(tail, table, "<" * (stepped.count(0) + (live[0] > 0))))
    return layout_fragments(parts)


def _arms(tail: Sequence[int], table: str, lead: str) -> str:
    """Return the walks past ``table``, from the last flag of ``tail``.

    A walk goes on off the left end, so the arm of a set flag halts in it.  A
    walk ends on cell 0 only at the last answer, its row's; the arm the program
    ends with stops there, and every piece after any other arm starts with
    ``<``, which walks it off the left end.
    """
    if not tail:
        return lead + "".join("<" + "*" * int(bit) for bit in table)
    *rest, weight = tail
    back = "<" * bool(rest)
    if not weight:
        return back + _arms(rest, table, lead)
    size = abs(weight)
    least, most = table[:-size], table[size:]
    clear, flagged = (least, most) if weight > 0 else (most, least)
    inner = _arms(rest, flagged, lead)
    return f"[{back}{inner}]{back}{_arms(rest, clear, lead)}"


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare commands after removing layout newlines."""
    return template.replace("\n", "") == plain.replace("\n", "")


def smallfuck_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.truth_table, request.width)


def smallfuck_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Compare the single line with its balanced fit."""
    return _WRAPPER.balance_template(request.template_source())
