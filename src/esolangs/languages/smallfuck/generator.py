"""Smallfuck Boolean templates: pointer walks, banded Davio trees and word lookups.

Every slot is one character, ``*`` or a no-op, on the cell under the
pointer.  A pointer walk follows each with ``[>]``, as many ``>`` as the
input weighs, so the pointer stops at cell 3 plus the row's index and a
leftward walk paints that index's answer onto cell 2
(:func:`_pointer_walk`).  Inputs the table cannot tell apart share one
weight, so a symmetric table indexes by its count of ones.  Where the
leading inputs leave only two tables, one walk paints which and a second
walks on that bit (:func:`_split`).  Where few states read the inputs one at
a time, a loop walks them (:mod:`.walk`): n=12 two adjacent ones 916 -> 212
chars.  The other routes step three cells
after a slot.

For suffix inputs y,z, write f=K xor yA xor zB xor yzC.  Prefix leaves
XOR K into the result and A/B/C into three spare band-five cells; one
shared tail applies y and z.  Deferred residuals and the complemented
paired-root decoder share this coefficient engine. Definitions advance in
depth. A word lookup stores one flag per answer between the compacted prefix
and the suffix inputs, which move past it. Affine tables also race an XOR chain.

Size:
    O(T) dense; n=10 random 1847: 2,588 chars, n=10 parity: 58 chars,
    n=10 and: 55 chars. Constants: zero n; one n + 3.

Decisions:
    Two-input Davio saves 32.13/29.84% at n=7/8; small tables grow and
    execute more commands ([ablations.davio_two_inputs]). Three weights
    require five-level bands. One-input Davio and local ANF fail admission.
    From six inputs the Davio tree races both polarities of a word
    ([ablations.answer_words]) with the suffix bits moved past it
    ([ablations.far_suffix_20261217]), never walked back over
    ([ablations.one_way_words]).
    The pointer walk wins every symmetric table and random tables through
    eleven inputs ([ablations.pointer_walk]); a class of g interchangeable
    inputs is a digit of g + 1 values ([ablations.class_weights]).
"""

from collections.abc import Callable
from functools import cache, partial
from itertools import pairwise

from esolangs.generation.helpers import (
    _validate_truth_table,
    in_input_order,
    move_text,
)
from esolangs.generation.projection import (
    SignedSum,
    SplitLookup,
    input_weights,
    signed_sums,
    split_lookups,
)
from esolangs.generation.requests import BalanceRequest, GenerationRequest, TruthTable
from esolangs.generation.shared_block import (
    FoldedTree,
    RepeatedSpans,
    _repeated_blocks,
    repeated_bank,
    repeated_blocks,
)
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.generation.wrap import TokenWrapper
from esolangs.languages.smallfuck._tree import _INPUT, BAND, _smallfuck_tree
from esolangs.languages.smallfuck.lookup import shorter_word
from esolangs.languages.smallfuck.walk import walk

_NARROW_INPUT = InputSlot(1, ("x", "*"))
_WRAPPER = TokenWrapper(r"[\s\S]")


def smallfuck(truth_table: str, width: int | None = None) -> str:
    """Return a Smallfuck template whose final tape cell 2 is the answer."""
    return _layout(TruthTable(truth_table), width).source


def _layout(table: TruthTable, width: int | None) -> TemplateLayout:
    n = table.arity
    lookup = input_weights(table.bits, n)
    plain = SignedSum(lookup.weights, 0, lookup.table)
    natural = min(
        map(_pointer_walk, [plain, *signed_sums(lookup)]),
        key=lambda layout: len(layout.source),
    )
    halves = map(_split, split_lookups(lookup, lambda stage: len(stage.table)))
    natural = min([natural, *halves], key=lambda layout: len(layout.source))
    if len(natural.source) > len(_INPUT) * n:
        # Every other route spends 4n characters on its input walk.
        natural = min(
            _narrow(_banded(table)), natural, key=lambda layout: len(layout.source)
        )
    walked = walk(table.bits, n)
    if walked is not None and len(walked.source) < len(natural.source):
        natural = walked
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
    end halts.  Majority at n=12: 4,674 -> 70 chars.
    """
    weights, _, table = lookup
    lead = next((i for i, weight in enumerate(weights) if weight), len(weights))
    rest = weights[lead:]
    # A constant leaves no flag, so its one answer is painted in place.
    start = 3 if rest else 2
    marks = "<".join("*" if bit == "1" else "" for bit in table)
    walk = ("<" * (start - 2 + rest.count(0)) + marks).rstrip("<")
    parts: list[TemplateToken] = [*(_NARROW_INPUT,) * lead]
    parts.append(">" * start if walk else "")
    for weight in rest:
        flip = "*" * (weight < 0)
        step = f"{flip}[{'>' * abs(weight)}]" if weight else ">"
        parts += [_NARROW_INPUT, step]
    parts.append(walk)
    return layout_fragments(parts)


def _split(split: SplitLookup) -> TemplateLayout:
    """Return the layout that walks to a bit, then walks on it.

    The first walk steps two cells an entry and paints its bit on the odd
    cell below itself without running off; the even cells under it are ones,
    so ``[<<]`` brings the pointer home from any stop.  The bit then jumps
    ``far``, past all that walk wrote, and the second walk's table holds its
    two blocks ``far`` apart (:func:`~esolangs.generation.projection.
    split_lookups`).
    """
    first, table = split.first, split.first.table
    n = len(first.weights)
    cut = max(i for i, weight in enumerate(first.weights) if weight) + 1
    lead = next(i for i, weight in enumerate(first.weights) if weight)
    other = next(i for i in range(cut, n) if split.second.weights[i])
    steps = first.weights[lead:cut]
    bit = 2 * table.rfind("1") + 1
    last = bit + 2 + 2 * (steps.count(0) + len(table) - 1)
    clear = last - bit + 1
    low, high = split.blocks()
    far = max(clear, len(low))
    marks = "<".join(
        "*" if entry == "1" else "" for entry in low.ljust(far, "0") + high
    )
    # Ignored leading slots land on cell 0, which is cleared for the trail.
    parts: list[TemplateToken] = [*(_NARROW_INPUT,) * lead, "[*]" if lead else ""]
    length = len(table)
    ahead = bit + 2 - 2 * length
    parts.append(">>*" * length + move_text(0, ahead, ">", "<"))
    for weight in steps:
        flip = "*" * (weight < 0)
        parts += [_NARROW_INPUT, f"{flip}[{'>>' * abs(weight)}]" if weight else ">>"]
    paint = "<<".join("*" if entry == "1" else "" for entry in table)
    parts.append(("<<" + "<<" * steps.count(0) + paint).rstrip("<") + ">[<<]")
    parts += [_NARROW_INPUT] * (other - cut)
    # Cell 2 is the trail's first one; it holds the answer from here.
    parts.append(">>*" + move_text(2, bit, ">", "<") + f"[{'>' * far}]" + ">" * clear)
    rest = split.second.weights[other:]
    for weight in rest:
        flip = "*" * (weight < 0)
        step = f"{flip}[{'>' * abs(weight)}]" if weight else ">"
        parts += [_NARROW_INPUT, step]
    offset = bit + clear + rest.count(0) - 2
    parts.append(("<" * offset + marks).rstrip("<"))
    return layout_fragments(parts)


def _banded(table: TruthTable) -> TemplateLayout:
    """Return the shortest of the tree, chain and word layouts."""
    truth_table = table.bits
    analyze = cache(partial(FoldedTree.build, include_single=True))
    natural = in_input_order(truth_table, partial(_smallfuck_ordered, analyze=analyze))
    n = table.arity
    # A chain of ifs is cheap and an else is not, so AND-like tables beat their
    # OR-like duals; the reversed table behind a prologue that flips every
    # input cell once (the setters stay as they are) reaches the cheap polarity.
    # Likewise the complement behind a closing flip of cell 2.
    flipped = "".join("10"[int(bit)] for bit in truth_table)
    twins = [
        in_input_order(
            polarity[::-1] if negate else polarity,
            partial(
                _smallfuck_ordered,
                analyze=analyze,
                negate=negate,
                complement=complement,
            ),
        )
        for polarity, complement in ((truth_table, False), (flipped, True))
        for negate in (False, True)
        if negate or complement
    ]
    natural = min(natural, *twins, key=lambda layout: len(layout.source))
    if (form := table.affine()) is not None and any(form.coefficients):
        natural = min(
            natural,
            _xor_chain(n, form.bias, form.coefficients),
            key=lambda layout: len(layout.source),
        )
    if n >= 6 and (body := shorter_word(truth_table, n, len(natural.source) - 4 * n)):
        natural = layout_fragments((*(_INPUT,) * n, body))
    return natural


def _narrow(layout: TemplateLayout) -> TemplateLayout:
    """Move the pointer walk out of each four-character slot."""
    start, end = layout.spans[0][0], layout.spans[-1][1]
    inputs = (_NARROW_INPUT, ">>>") * len(layout.spans)
    return layout_fragments((layout.source[:start], *inputs, layout.source[end:]))


def _xor_chain(n: int, bias: int, coefficients: tuple[int, ...]) -> TemplateLayout:
    """Fold each counted input cell down into the next, ending in cell 2.

    ``[*...*...]`` clears a set cell and flips the one below, so the chain
    leaves the XOR of the counted inputs in cell 2; the bias flips it once
    more ([ablations.xor_chain]).
    """
    cells = [3 * i for i, c in enumerate(coefficients) if c]
    out = ["<" * (3 * n - cells[-1])]
    for here, below in pairwise([*reversed(cells), 2]):
        down, up = move_text(here, below, ">", "<"), move_text(below, here, ">", "<")
        out.append(f"[*{down}*{up}]{down}")
    return layout_fragments((*(_INPUT,) * n, "".join(out), "*" if bias else ""))


def _smallfuck_ordered(
    table: str,
    perm: tuple[int, ...],
    *,
    analyze: Callable[[str], FoldedTree] | None = None,
    negate: bool = False,
    complement: bool = False,
) -> TemplateLayout:
    """Compare the plain tree, deferred residuals and paired roots.

    Deferred plans are the per-level residuals and the unranked same-level
    bank.  The single-residual and ranked-bank forms were retired at 1.2%
    jointly (n=8..12, 40 to 250 tables per class); dropping the per-level
    plan too costs 10.4% on a tiled n=6 table.  A plan above the command
    bound is a cost-model bug and aborts.
    """
    n = len(perm)
    analysis = (
        FoldedTree.build(table, include_single=True)
        if analyze is None
        else analyze(table)
    )
    repeats = [block for block in analysis.repeats if block[2] > 0]
    forms = []
    # Historical pre-Davio measurements.
    # The bank: random 0%, majority +14.1% at n=10; per-level: parity +40-130%.
    plans = dict.fromkeys(
        [
            (repeated_blocks(table, repeats=repeats), ()),
            repeated_bank(table, ranked=False, repeats=repeats),
        ]
    )
    # Paired roots: random +15.9/+20.5/+23.2% at n=9/10/11 (12 tables),
    # +5.7% at n=8, 0% below.
    paired = _paired_roots(table, spans=analysis.repeats)
    band = BAND
    forms.append(
        _smallfuck_tree(
            table,
            perm,
            band=band,
            negate=negate,
            complement=complement,
            analysis=analysis,
        )
    )
    for blocks, flags in plans:
        if blocks:
            forms.append(
                _smallfuck_tree(
                    table,
                    perm,
                    analysis=analysis,
                    shared_blocks=blocks,
                    flag_levels=flags,
                    band=band,
                    negate=negate,
                    complement=complement,
                )
            )
    if paired:
        forms.append(
            _smallfuck_tree(
                table,
                perm,
                analysis=analysis,
                paired_roots=paired,
                band=band,
                negate=negate,
                complement=complement,
            )
        )
    bound = 9 * n * n + 100 * n + 20
    for _, cost in forms:
        if cost > bound:
            raise AssertionError(f"worst-case cost {cost} exceeds {bound}")
    return min((layout for layout, _ in forms), key=lambda layout: len(layout.source))


def _paired_roots(
    table: str, *, spans: RepeatedSpans | None = None
) -> tuple[tuple[int, int], ...]:
    """Return repeated two-input functions, identifying complements."""
    n = _validate_truth_table(table)
    if n < 4:
        return ()
    pairs: dict[int, tuple[int, int]] = {}
    found = _repeated_blocks(table, include_single=True) if spans is None else spans
    for depth, row, saving in found:
        if depth == n - 2:
            word = int(table[row : row + 4], 2)
            canonical = min(word, word ^ 15)
            previous, first = pairs.get(canonical, (0, row))
            pairs[canonical] = (previous + saving // 4 + 1, first)
    return tuple((code, row) for code, (copies, row) in pairs.items() if copies > 1)


def _same_layout(template: str, plain: str, _layout: object) -> bool:
    """Compare commands after removing layout newlines."""
    return template.replace("\n", "") == plain.replace("\n", "")


def smallfuck_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.truth_table, request.width)


def smallfuck_balance_request(request: BalanceRequest) -> TemplateLayout:
    """Compare the single line with its balanced fit."""
    return _WRAPPER.balance_template(request.template_source())
