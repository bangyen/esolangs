"""!dragon!eater!67!loves!eating!children! template: a queue chain, then a flag tree.

The template builds a chain inside the start queue S: ``W_i = [M_i, F_i,
W_i+1]`` with ``W_n = [M_n, F_n, L]``.  F is ``[E]``; M is ``[E]`` emptied by
the input setter ``,`` for 0 or kept by ``.`` for 1.  A node in ``W_i``
tests M with ``[``, F with a second ``[``, enters ``W_i+1`` for the chosen
child and leaves ``W_i = [W_i+1]``.  A leaf marks L.  The tail walks to
``W_n`` and, iff L is marked, leaves S holding one empty queue: the dump
``[[]]`` is 1 and ``[[[...`` is 0.

A constant subtree in ``W_i`` drops M and F at each level.
Equal halves skip the tests.  Generation and source are O(T).

A symmetric table races a count: ``S = [W_1, P]`` holds output k as
``P``'s k-th entry, and each input drops ``P``'s front on 1 or its back
on 0, leaving the count's entry.  It ships from n=5, O(n^2) chars.

From n=6 the upper inputs pick a chunk, a queue of items holding two answers
each as a count; the lower inputs but the last drop half the items, and the
last adds to the one left (:func:`_chunked`).

Size:
    11T + 19n - 18 chars at most for 2<=n<=5, 25 at n=1, about 3T from n=6
    (the chunked tree); n=4 parity: 218 chars, worst at n=8: 1,297 chars.
    n=10 random 1847: 3,341 chars; n=12 random 1847: 11,415 chars (9.3x
    over log2(10)).
    Where shorter, a shared route (:mod:`.shared`) replaces both:
    mod3_narrow n=16 2,041 chars against 655,650.

Decisions:
    The page leaves ``:`` copy-or-share open; no program here emits ``:``
    or ``;``, moves above S or dequeues an empty queue.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR
from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_dragon,
)

_INPUT = InputSlot(1, PAIR)


#: A last-level node in ``W_n = [M, F, L]`` by its (zero, one) rows: the tail
#: reads ``W_n``'s front, and M, F and L are the input, non-empty and empty.
_LAST = {(0, 0): "..", (1, 1): ",", (0, 1): "", (1, 0): "[,,!],"}


def _constant(bit: int, levels: int) -> str:
    """Leave the current ``W`` a chain ``levels`` deep whose last front answers ``bit``.

    ``levels`` counts the ``W`` queues from this one down to ``W_n``; M and F
    drop at each level.
    """
    m = levels - 1
    return _cancel(",,v" * m + _LAST[bit, bit] + "^" * m)


def _cancel(source: str) -> str:
    """Drop ``v^`` pairs: entering the front queue and leaving it is a no-op."""
    return source.replace("v^", "")


def _chain(n: int) -> list[str | InputSlot]:
    """Build ``S = [W_1]`` with ``W_i = [M_i, F_i, W_i+1]``, cursor in ``W_1``."""
    prefix: list[str | InputSlot] = ["!v"]
    for i in range(n):
        # W = [M]; set M; enqueue F, rotate it ahead to fill it; W = [M, F].
        prefix += ["!v!", _INPUT, "^!.v!^."]
        prefix.append("!..v" if i < n - 1 else "!")
    prefix.append("^." * (n - 1))
    return prefix


def _layout(truth_table: str) -> TemplateLayout:
    """The shortest of the tree, chunked tree, counted template and shared route."""
    layouts = [_tree(truth_table)]
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    if n >= 6 and used:  # [ablations.paired_items]
        # A chunk reads half the essential inputs and one or two more.
        width = len(used) // 2 + 2
        for first in {used[max(0, len(used) - w)] for w in (width - 1, width)}:
            layouts += [
                _chunked(truth_table, n - first, inverted=inverted)
                for inverted in (False, True)
            ]
    if (outputs := counted_outputs(truth_table, n)) is not None:
        layouts.append(_counted(outputs))
    beat = min(len(layout.source) for layout in layouts)
    if (shared := shared_dragon(truth_table, beat)) is not None:
        layouts.append(shared)
    # min keeps the first of equals: ties keep the tree.
    return min(layouts, key=lambda layout: len(layout.source))


#: How many ``E`` an item holds for its answers to a last low input of 0 and 1.
#: That input adds one if set, and :data:`_PICK` reads 1, 1, 0, 0, 1 at 0..4,
#: where every pair of answers is a pair of neighbours.
_ITEM = {"11": 0, "10": 1, "00": 2, "01": 3}
#: In an item of ``c``: put ``[E]`` in front of ``c`` others and rotate ten
#: places, which brings it back to the front iff ``c + 1`` divides ten.
_PICK = "!v!^" + "." * 10


def _encode_chunk(bits: str) -> str:
    """Build a queue of items, two answers each, in one pass."""
    counts = [_ITEM[bits[i : i + 2]] for i in range(0, len(bits), 2)]
    out = "!" * len(counts)
    if any(counts):
        out += "".join(f"v{'!' * count}^." for count in counts)
    return _cancel(out)


def _chunked(truth_table: str, b: int, *, inverted: bool = False) -> TemplateLayout:
    """Upper decision tree of depth ``n - b`` storing chunk queues.

    A chunk holds its ``2^b`` rows read at the essential low inputs, of which
    it needs one; an ignored low input's decoder step only drops its M and F,
    and an upper node with equal halves skips its test as in the tree.
    ``inverted`` stores the complement, whose pairs of zeros are free, and
    negates the tail.
    """
    if inverted:
        truth_table = truth_table.translate(str.maketrans("01", "10"))
    n = len(truth_table).bit_length() - 1
    h = n - b
    kept = set(essential_inputs(truth_table, n))
    low = [i - h for i in range(h, n) if i in kept]
    block = 1 << len(low) - 1
    ids = subtree_ids(truth_table)
    prefix = _chain(n)
    chunks: list[str] = []
    stack: list[str | tuple[int, int]] = [(0, 0)]
    while stack:
        task = stack.pop()
        if isinstance(task, str):
            chunks.append(task)
            continue
        depth, k = task
        if depth == h:
            rows = truth_table[k << b : (k + 1) << b]
            bits = read_at(rows, low, b) if len(low) < b else rows
            chunks.append("!..." + "v" + _encode_chunk(bits) + "^")
            continue
        z, o = 2 * k, 2 * k + 1
        if ids[depth + 1][z] == ids[depth + 1][o]:
            parts: list[str | tuple[int, int]] = [",,v", (depth + 1, z), "^"]
        else:
            parts = ["[,,v", (depth + 1, o), "^!!.],[,v", (depth + 1, z), "^!.],"]
        stack.extend(reversed(parts))
    body = _cancel("".join(chunks))
    trimmed = body.rstrip("^")
    up = len(body) - len(trimmed)
    walk = "^" * max(0, up - h) + "v" * max(0, h - up)
    dec = [walk, "."]
    half = block
    for step in range(b):
        # W_{h+1} holds [W_{h+2}, C] (two items) at step 0, so rotate twice.
        rot = ".." if step == 0 else "."
        visit = "^" * step + ".v{}^." + "v" * step
        if step not in low:
            dec.append(",,")
        elif step == low[-1]:
            # One item is left: add the input to it.
            dec.append("[,," + visit.format("v!^") + "!!" + rot + "],,")
        else:
            half //= 2
            dec.append("[,," + visit.format("," * half) + "!!" + rot + "],")
            dec.append("[," + visit.format("." * half + "," * half) + "!" + rot + "],")
        dec.append("v" * (step < b - 1))
    dec.append("^" * (b - 1) + ".vv" + _PICK)
    climb, desc = "^" * (h + 3), "v" * (h + 3)
    if inverted:
        # A stored 1 leaves [E] behind W_1, so the last `,` uncovers it
        # instead of the new E.
        dec.append(f"[{climb}!.v!^.{desc}!,]{climb}!,")
    else:
        dec.append(f"[{climb}!,]")
    return layout_fragments((*prefix, trimmed + "".join(dec)))


def _counted(outputs: str) -> TemplateLayout:
    """Keep the outputs by set count in ``P`` beside the chain; drop one per input.

    ``S = [W_1, P]`` with ``P = [Q_0 .. Q_n]``, ``Q_k`` empty iff output k is 1.
    Input i climbs to S, rotates P ahead, and drops P's front on a 1 or, after
    rotating the other entries past, its back on a 0, then descends again.
    The last entry decides the dump: ``[[]]`` when empty, else ``[[[]]]``.
    """
    n = len(outputs) - 1
    build = ["^!.v"]
    for k, bit in enumerate(outputs):
        build.append("!" + ("." * k + "v!^." if bit == "0" else ""))
    build.append("^.v")
    for i in range(1, n + 1):
        climb, descend = "^" * (i + 1) + ".v", "^." + "v" * (i + 1)
        one = climb + "," + descend
        zero = climb + "." * (n + 1 - i) + "," + descend
        build.append("[,,v" + one + "^!!.],[,v" + zero + "^!.]," + "v" * (i < n))
    build.append("^" * n + ",v[,!!],")
    return layout_fragments((*_chain(n), "".join(build)))


def _tree(truth_table: str) -> TemplateLayout:
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    prefix = _chain(n)
    chunks: list[str] = []
    stack: list[str | tuple[int, int]] = [(0, 0)]
    while stack:
        task = stack.pop()
        if isinstance(task, str):
            chunks.append(task)
            continue
        depth, k = task
        node = ids[depth][k]
        z, o = 2 * k, 2 * k + 1
        if depth == n - 1:
            chunks.append(_LAST[ids[n][z], ids[n][o]])
            continue
        if node < 2:
            chunks.append(_constant(node, n - depth))
            continue
        if ids[depth + 1][z] == ids[depth + 1][o]:
            parts: list[str | tuple[int, int]] = [",,v", (depth + 1, z), "^"]
        else:
            parts = ["[,,v", (depth + 1, o), "^!!.],[,v", (depth + 1, z), "^!.],"]
        stack.extend(reversed(parts))
    body = _cancel("".join(chunks))
    # The tail climbs to S and walks to W_n; every W left holds its child at
    # the front, so a trailing climb cancels against the walk.
    trimmed = body.rstrip("^")
    up = 1 + len(body) - len(trimmed)
    tail = "^" * (up - min(up, n)) + "v" * (n - min(up, n)) + "[" + "^" * n + "!,]"
    return layout_fragments((*prefix, trimmed + tail))


def dragon_eater_67_loves_eating_children_request(
    request: GenerationRequest,
) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
