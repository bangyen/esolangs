"""Retrograde Boolean generator: a native reversible conditional tree.

Input setters visit cells 0..n-1 once; zero is a forward-inert half-toggle
and one a toggle. The tree preserves these bits, toggles answer cell n for
one, then ends there. A single turn can select the forward/backward
functions of one child; constant half-toggles seed input literals. Each
conditional restores its input bit, pointer and entry direction. Source
is emitted into chunks.  Rank preprocessing uses expected constant-time
lookups on O(log T)-bit words; construction and source are O(T).  The
answer cell left of the inputs races cell n: a test walks to it and back
(first input alone: 51 to 30 characters at n=8).

A dense table instead stores its entries once and walks to the indexed
one (:func:`lookup_layout`).

Size:
    Worst 9 and 25 characters at n=1, 2; from n=3 the lookup's
    3T/2+13*2^b+2^(m+1)+11m+4b-16 (b = max(1, (n-2)//2), m = n-b);
    n=10 random 1847: 1,938 chars.
    Where shorter, a shared route (:mod:`.shared`) replaces the tree:
    narrow_automaton(16, 4, 1) 1,443 chars against 69,549.  It also runs from
    the last input: an 8-way mux, selector last, n=11: 3,613 -> 2,799 chars,
    or tests two numbers' bits in step (:func:`_in_step`): a & b nonzero on
    six bits each, 1,765 -> 422 chars.

    A table symmetric in its essential inputs walks to one of its outputs
    by one-count (:func:`counted_layout`): n=12 majority 200 chars.
    Where the leading inputs leave only two tables, a route for which one
    runs into a route that reads that bit first (:func:`_split`).
    Inputs it cannot tell apart otherwise share a weight, a count a class
    ([ablations.class_weights]).

Decisions:
    A symmetric table counts in unary, by position: nesting the literal
    idiom ``*{ }*`` computes the XNOR of its controls, not their AND, so a
    binary counter's carries need the branch idiom, a tree per counter bit.
"""

from collections.abc import Iterator
from itertools import pairwise

from esolangs.generation.helpers import (
    subtree_ids,
)
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    named_orders,
    read_at,
    signed_sums,
    split_tables,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import (
    InputSlot,
    TemplateLayout,
    TemplateToken,
    layout_fragments,
)
from esolangs.languages.retrograde.descriptor import PAIR
from esolangs.languages.retrograde.shared import _move, shared_retrograde

_INPUT = InputSlot(1, PAIR)


def _moves(source: str) -> str:
    """Cancel adjacent inverse moves, valid in either direction of execution."""
    # Minimal spelling, in either direction: [ablations.inverse_moves].
    reduced: list[str] = []
    for c in source:
        if reduced and reduced[-1] + c in ("><", "<>"):
            reduced.pop()
        else:
            reduced.append(c)
    return "".join(reduced)


def retrograde(truth_table: str) -> str:
    """Return a template whose final current cell is the requested answer."""
    return _layout(truth_table).source


def _layout(truth_table: str) -> TemplateLayout:
    # The answer cell right of the inputs suits late tests, left of them
    # early ones: a test walks from its input to the answer and back.
    return min(
        (_tree(truth_table, left=left) for left in (False, True)),
        key=lambda layout: len(layout.source),
    )


def _tree(truth_table: str, *, left: bool) -> TemplateLayout:
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    prefix = (*(_INPUT, ">") * (n - 1), _INPUT)
    if ids[0][0] < 2:
        return layout_fragments((*prefix, ">*" if ids[0][0] else ">"))

    def go(depth: int) -> tuple[str, str]:
        if left:
            return "<" * (depth + 1), ">" * (depth + 1)
        return ">" * (n - depth), "<" * (n - depth)

    backs = [list(level) for level in ids]
    kinds = [[""] * len(level) for level in ids]
    fresh = max(map(max, ids)) + 1
    # Intern the backward functions of chosen blocks from child ids.
    # For example, 0010 runs backward as 0001 (see the ablation record).
    # The map is an involution, so testing the one child covers both orientations.
    for depth in reversed(range(n)):
        rank = {
            tuple(ids[depth + 1][2 * k : 2 * k + 2]): sub
            for k, sub in enumerate(ids[depth])
            if sub >= 2
        }
        for k, node in enumerate(ids[depth]):
            if node < 2:
                continue
            z, o = ids[depth + 1][2 * k : 2 * k + 2]
            zb, ob = backs[depth + 1][2 * k : 2 * k + 2]
            if z == o:
                kind = "skip"
                low = high = zb
            elif z < 2 and o < 2:
                kind = "literal"
                low, high = o, z
            elif ob == z:
                kind = "one"
                low, high = o, z
            else:
                kind = "branch"
                low, high = zb, ob
            kinds[depth][k] = kind
            # Reversal is constant iff its subtree is; this node is nonconstant.
            key = low, high
            if key not in rank:
                rank[key] = fresh
                fresh += 1
            backs[depth][k] = rank[key]
    # [ablations.trick_prototype_20261102_bidirectional_sibling]
    chunks = [">", "<" * n]
    stack: list[str | tuple[int, int]] = [(0, 0)]
    while stack:
        task = stack.pop()
        if isinstance(task, str):
            chunks.append(task)
            continue
        depth, k = task
        node = ids[depth][k]
        kind = kinds[depth][k]
        z, o = 2 * k, 2 * k + 1
        parts: list[str | tuple[int, int]]
        if node < 2:
            # Branch tasks omit zero children; skip/one tasks cannot select zero.
            there, back = go(depth)
            parts = [there, "*", back]
        elif kind == "skip":
            parts = [">", (depth + 1, z), "<"]
        elif kind == "literal":
            there, back = go(depth)
            parts = ["*{", there, "/" if ids[depth + 1][o] else "\\", back, "}*"]
        elif kind == "one":
            parts = ["*{", ">", (depth + 1, o), "<", "}*"]
        else:
            parts = ["*{{*"]
            if ids[depth + 1][o]:
                parts += [">", (depth + 1, o), "<"]
            parts += ["}{*"]
            if ids[depth + 1][z]:
                parts += [">", (depth + 1, z), "<"]
            parts += ["}}"]
        stack.extend(reversed(parts))
    chunks.append("<" if left else ">" * n)
    return layout_fragments((*prefix, _moves("".join(chunks))))


#: On a 1 the walked cell moves ``k`` right and marks its fresh landing
#: cell 1; on a 0 it stays and the cell ends 0.  The branch idiom with a
#: one-arm that moves: its closing braces test only the landing cell.
_MOVE = "*{{*", "*}{*}}"


def _walked(block: str) -> str:
    """Return ``block`` reordered by the cells a walk over it lands on.

    A walked input moves when its bit differs from the cell it lands on,
    which is 1 exactly after a move: walk bit ``i`` is the XOR of the
    block's index bits through ``i``.
    """
    # Cell c holds the row whose prefix XOR is c: the Gray code of c.
    return "".join(block[c ^ (c >> 1)] for c in range(len(block)))


def lookup_layout(truth_table: str) -> TemplateLayout:
    """Store the table once and walk to the entry the inputs index.

    The first ``b = max(1, (k-2)//2)`` of the k essential inputs sit in
    prefix cells and branch in code; each arm writes only its block of
    ``2^m`` entries (``m = k - b``), one cell each, and ends one fresh cell
    on, marked 1 on the one-arm, which is all its closing braces test.  A
    spacer then starts the walk, where each remaining input's slot sets the
    cell under the pointer and :data:`_MOVE` moves ``2^place`` cells on a
    1.  The program steps back over the block to the entry; a mostly-1
    table stores its complement and toggles the answer.  The depth is the
    shortest on 30 random tables an arity from n=3 to 16
    (notes/rg/proto2.py).
    """
    n = len(truth_table).bit_length() - 1
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    flip = entries.count("1") * 2 > len(entries)
    if flip:
        entries = entries.translate(str.maketrans("01", "10"))
    k = len(kept)
    split = min(k, max(1, (k - 2) // 2))
    m = k - split
    walked = kept[split] if split < k else n
    prefix = [i for i in range(n) if i < walked]
    cell = {i: c for c, i in enumerate(prefix)}
    branch = [cell[i] for i in kept[:split]]
    parts: list[str | InputSlot] = []
    for c in range(len(prefix)):
        parts += [">"] * bool(c) + [_INPUT]

    def arm(block: str, depth: int, here: int) -> str:
        if depth == split:
            data = _walked(block)
            return ">" * (len(prefix) - here) + ">".join(
                "*" if bit == "1" else "" for bit in data
            )
        half = len(block) // 2
        step = ">" * (branch[depth] - here)
        return (
            step
            + _MOVE[0]
            + arm(block[half:], depth + 1, branch[depth])
            + ">"
            + _MOVE[1][:4]
            + arm(block[:half], depth + 1, branch[depth])
            + ">}}"
        )

    here = len(prefix) - 1 if prefix else 0
    if branch:
        parts.append("<" * (here - branch[0]))
        here = branch[0]
    parts.append(arm(entries, 0, here) + ">" + ">" * (split == 0))
    for i in range(walked, n):
        if i in kept:
            place = k - 1 - kept.index(i)
            parts += [_INPUT, _MOVE[0] + ">" * (1 << place) + _MOVE[1]]
        else:
            parts += ["<", _INPUT, ">"]
    parts.append("<" * ((1 << m) + max(split, 1)) + "*" * flip)
    return layout_fragments(parts)


def counted_layout(truth_table: str) -> TemplateLayout | None:
    """Walk to the output for the one-count, or None with no inputs to count.

    The outputs by count of the m essential inputs sit in cells 0..m.  Each
    slot then sets a fresh cell and :data:`_MOVE` steps one cell on a 1; a
    further step leaves its mark, so the next slot is fresh too and the
    pointer ends ``n`` cells plus the count past cell m + 1.  An ignored
    input's slot only steps on.  13 chars an essential input, 2 an ignored
    one, at most 2m + 2 for the outputs and n + m + 1 to step back.

    Inputs an unsymmetric table cannot tell apart share a weight: a 1 steps
    that many cells, every one ahead still fresh, over the outputs by a
    count a class.
    """
    n = len(truth_table).bit_length() - 1
    kept = essential_inputs(truth_table, n)
    outputs = counted_outputs(read_at(truth_table, kept, n), len(kept))
    if outputs:
        return _stepped(SignedSum(tuple(int(i in kept) for i in range(n)), 0, outputs))
    lookups = signed_sums(input_weights(truth_table, n))
    return min(
        map(_stepped, lookups), key=lambda layout: len(layout.source), default=None
    )


def _stepped(lookup: SignedSum) -> TemplateLayout:
    """Step each set input's weight past the outputs by their sum.

    A negative weight steps on a 0: its slot is not toggled first.
    """
    weights, _, outputs = lookup
    parts: list[str | InputSlot] = [
        ">".join("*" * (bit == "1") for bit in outputs) + ">"
    ]
    for weight in weights:
        test = _MOVE[0] if weight > 0 else _MOVE[0][1:]
        step = test + ">" * abs(weight) + _MOVE[1] + ">"
        parts += [_INPUT, step if weight else ">"]
    parts.append("<" * (len(weights) + len(outputs)))
    return layout_fragments(parts)


def retrograde_request(request: GenerationRequest) -> TemplateLayout:
    """Emit the shortest route for the table or, toggled at the end, its complement.

    The halt prints the current bit and every route halts running forward, so
    a trailing ``/`` is the NOT: OR runs NOR's program.  No route ends in
    ``/``, so the proofs can tell the complement's toggle by it
    ([ablations.complement_route]).
    """
    flipped = _routes(request.table.translate(str.maketrans("01", "10")))
    return min(
        (_routes(request.table), layout_fragments((*flipped.fragments(), "/"))),
        key=lambda layout: len(layout.source),
    )


def _split(table: str) -> Iterator[TemplateLayout]:
    """Find a bit, then run a second route that finds it in its first cell.

    A tree with the answer right of its inputs, and a shared program, end on
    that answer with every cell past it zero; a route that opens with a slot
    runs from there without it
    (:func:`~esolangs.generation.projection.split_tables`).
    """
    n = len(table).bit_length() - 1
    for _, bit, rest in split_tables(table, n):
        leading = [
            route(polarity)
            for route in (lambda t: _tree(t, left=False), shared_retrograde)
            for polarity in (bit, bit.translate(str.maketrans("01", "10")))
        ]
        # The last two came from the complement, so a toggle puts them right.
        first = min(
            (
                (*layout.fragments(), *["/"] * (at % 2))
                for at, layout in enumerate(leading)
                if layout is not None
            ),
            key=lambda parts: len(layout_fragments(parts).source),
        )
        later = [_tree(rest, left=False), lookup_layout(rest), shared_retrograde(rest)]
        opened = (tuple(layout.fragments()) for layout in later if layout is not None)
        # Nothing before the first slot: the bit's cell is where it would write.
        second = min(
            (parts[2:] for parts in opened if not parts[0]),
            key=lambda parts: len(layout_fragments(parts).source),
        )
        yield layout_fragments((*first, *second))


def _in_step(table: str) -> Iterator[TemplateLayout]:
    """Yield routes that test two numbers' bits in step, all inputs written first.

    A route's slots move ahead of its commands, each to the same cell.  They
    toggle, and no command before one reads its cell.
    """
    n = len(table).bit_length() - 1
    _, order, *_ = named_orders(range(n))
    paired = read_at(table, order, n)
    for layout in [shared_retrograde(paired), *_split(paired)]:
        if layout is None or (cells := _slot_cells(layout)) is None:
            continue
        visits = [cells[order.index(i)] for i in range(n)]
        parts: list[TemplateToken] = []
        for here, there in pairwise([*visits, cells[0]]):
            parts += [_INPUT, _move(here, there)]
        body = [part for part in layout.fragments() if isinstance(part, str)]
        yield layout_fragments((*parts[:-1], _moves("".join([str(parts[-1]), *body]))))


def _slot_cells(layout: TemplateLayout) -> list[int] | None:
    """Return each slot's cell, or None where a conditional may move the pointer.

    A lookup's arms end apart, and the inputs it walks by have no cell of their own.
    """
    cells, opened, at = [], [], 0
    for part in layout.fragments():
        if not isinstance(part, str):
            cells.append(at)
            continue
        for c in part:
            at += (c == ">") - (c == "<")
            if c == "{":
                opened.append(at)
            elif c == "}" and opened.pop() != at:
                return None
    return cells


def _routes(table: str) -> TemplateLayout:
    """Return the shortest of the tree, the shared, counted and lookup routes."""
    candidates = [_layout(table)]
    if len(table).bit_length() % 2:
        candidates += _in_step(table)
    # Last input first, a table may keep fewer subtables a level.
    for backward in (False, True):
        shared = shared_retrograde(table, backward=backward)
        if shared is not None:
            candidates.append(shared)
    if len(set(table)) > 1:
        candidates.append(lookup_layout(table))
    if (counted := counted_layout(table)) is not None:
        candidates.append(counted)
    candidates += _split(table)
    return min(candidates, key=lambda layout: len(layout.source))
