"""Smallfuck Boolean templates: a pointer walk, a word lookup or a loop over states.

Every slot is one character, ``*`` or a no-op, on the cell under the
pointer.  A pointer walk follows each with ``[>]``, as many ``>`` as the
input weighs, so the pointer stops at cell 3 plus the row's index and a
leftward walk paints that index's answer onto cell 2
(:func:`_pointer_walk`).  The weights are the row's, or a sum's a few of which
decide the table: a symmetric table indexes by its count of ones.

That walk takes T commands.  A word lookup (:mod:`.lookup`) reads the leading
inputs into a tree of words, one flag an answer, and the others pick from the
word, in about sqrt T.  Where few states read the inputs one at a time, a loop
walks them (:mod:`.walk`): n=12 two adjacent ones 916 -> 204 chars.

Size:
    O(T) dense; n=10 random 1847: 2,588 chars, n=10 parity: 58 chars,
    n=10 and: 55 chars. Constants: zero n; one n + 3.

Decisions:
    The word lookup misses the size bar and stays for its fewer commands
    ([ablations.answer_words]).
"""

from esolangs.generation.projection import (
    SignedSum,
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
from esolangs.languages.smallfuck.lookup import word_lookup
from esolangs.languages.smallfuck.walk import SLOT, walk

_WRAPPER = TokenWrapper(r"[\s\S]")


def smallfuck(truth_table: str, width: int | None = None) -> str:
    """Return a Smallfuck template whose final tape cell 2 is the answer."""
    return _layout(TruthTable(truth_table), width).source


def _layout(table: TruthTable, width: int | None) -> TemplateLayout:
    n = table.arity
    used = essential_inputs(table.bits, n)
    lookup = input_weights(table.bits, n, essential=used)
    plain = SignedSum(lookup.weights, 0, lookup.table)
    layouts = [_pointer_walk(each) for each in (plain, *signed_sums(lookup))]
    others = word_lookup(table.bits, n, used), walk(table.bits, n, used)
    layouts += [layout for layout in others if layout is not None]
    natural = min(layouts, key=lambda layout: len(layout.source))
    if width is None or width <= 0:
        return natural
    return _WRAPPER.wrap_template(natural, width)


def _pointer_walk(lookup: SignedSum) -> TemplateLayout:
    """Return the layout whose pointer stops at the row's index in ``lookup``.

    A set slot's ``[>]`` steps its weight and leaves the flag behind, at
    cell 3 or above; an ignored input's flag is stepped over, or stays on
    cell 0 before the first weighed one.  A negative weight flips the flag
    first, so a clear slot steps it.  Walking left from the stop, the
    index's answer is the one painted on cell 2, and running off the left
    end halts.
    """
    weights, _, table = lookup
    lead = next((i for i, weight in enumerate(weights) if weight), len(weights))
    rest = weights[lead:]
    # A constant leaves no flag, so its one answer is painted in place.
    start = 3 if rest else 2
    marks = "<".join("*" if bit == "1" else "" for bit in table)
    walk = ("<" * (start - 2 + rest.count(0)) + marks).rstrip("<")
    parts: list[TemplateToken] = [*(SLOT,) * lead]
    parts.append(">" * start if rest or walk else "")
    for weight in rest:
        flip = "*" * (weight < 0)
        step = f"{flip}[{'>' * abs(weight)}]" if weight else ">"
        parts += [SLOT, step]
    parts.append(walk)
    return layout_fragments(parts)


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare commands after removing layout newlines."""
    return template.replace("\n", "") == plain.replace("\n", "")


def smallfuck_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.truth_table, request.width)


def smallfuck_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Compare the single line with its balanced fit."""
    return _WRAPPER.balance_template(request.template_source())
