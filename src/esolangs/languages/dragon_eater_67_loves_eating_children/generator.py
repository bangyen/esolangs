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
on 0, leaving the count's entry.  It ships from n=5, O(n^2) chars.  Inputs the
table cannot tell apart share a weight, the entries each drops from the
outputs by a count a class.  A negative weight swaps the ends.

From four inputs the first pick a chunk, a queue of items holding two answers
each as a count, rewritten in place from chunk to chunk; the next drop half the
items each, and the last adds to the one left (:mod:`.chunks`).  Where the
leading inputs leave only two tables, one such lookup leaves the marker that a
second reads first.
A rest that splits again takes another.

A table few states answer races one loop over the inputs (:mod:`.walk`): n=12
two adjacent ones 243 chars against 1,505, and six more an input; two numbers
compared 353 against 3,343, their bits in step.

Size:
    11T + 19n - 18 chars at most for n=2, 3, 25 at n=1, about 1.8T on random
    tables from n=5 (the chunk lookup); n=4 parity: 153 chars.
    n=10 random 1847: 2,283 chars; n=12 random 1847: 8,018 chars.
    Where shorter, a shared route (:mod:`.shared`) replaces both.
    A random table by count over two interleaved classes of six:
    8,793 -> 2,038 chars.

Decisions:
    The page leaves ``:`` copy-or-share open; no program here emits ``:``
    or ``;``, moves above S or dequeues an empty queue.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.chunks import (
    cancel,
    chunk_dragon,
    load_chain,
    split_dragon,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.shared import (
    shared_dragon,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.walk import walk_dragon

#: A last-level node in ``W_n = [M, F, L]`` by its (zero, one) rows: the tail
#: reads ``W_n``'s front, and M, F and L are the input, non-empty and empty.
_LAST = {(0, 0): "..", (1, 1): ",", (0, 1): "", (1, 0): "[,,!],"}


def _constant(bit: int, levels: int) -> str:
    """Leave the current ``W`` a chain ``levels`` deep whose last front answers ``bit``.

    ``levels`` counts the ``W`` queues from this one down to ``W_n``; M and F
    drop at each level.
    """
    m = levels - 1
    return cancel(",,v" * m + _LAST[bit, bit] + "^" * m)


#: The fewest inputs for which a rewritten chunk races.
CHUNKED_FROM = 4


def _layout(truth_table: str) -> TemplateLayout:
    """The shortest of the tree, chunk lookup, count, shared route and walk."""
    layouts = [_tree(truth_table)]
    n = len(truth_table).bit_length() - 1
    used = essential_inputs(truth_table, n)
    if used and n >= CHUNKED_FROM:  # [ablations.rewritten_chunks]
        layouts.append(chunk_dragon(truth_table, n))
        layouts += [
            layout
            for tables in split_chains(truth_table, n)
            if (layout := split_dragon(tables)) is not None
        ]
    if (classed := counted_lookup(input_weights(truth_table, n))) is not None:
        layouts.append(_counted(classed.weights, classed.table))
    beat = min(len(layout.source) for layout in layouts)
    # Entry k is built past k others: quadratic text, not worth drawing.
    layouts += [
        _counted(signed.weights, signed.table)
        for signed in signed_lookups(input_weights(truth_table, n))
        if sum(k for k, bit in enumerate(signed.table) if bit == "0") < beat
    ]
    beat = min(len(layout.source) for layout in layouts)
    if (shared := shared_dragon(truth_table, beat)) is not None:
        layouts.append(shared)
    beat = min(len(layout.source) for layout in layouts)
    if used and (walked := walk_dragon(truth_table, beat)) is not None:
        layouts.append(walked)
    # min keeps the first of equals: ties keep the tree.
    return min(layouts, key=lambda layout: len(layout.source))


def _counted(weights: Sequence[int], outputs: str) -> TemplateLayout:
    """Keep the outputs by count in ``P`` beside the chain; drop a weight an input.

    ``S = [W_1, P]`` with ``P = [Q_0 .. Q_m]``, ``Q_k`` empty iff output k is 1.
    Input i climbs to S, rotates P ahead, and drops its weight from P's front
    on a 1 or, after rotating the other entries past, from its back on a 0
    (a negative weight the other way round),
    then descends again.  An ignored one drops its M and F.
    The last entry decides the dump: ``[[]]`` when empty, else ``[[[]]]``.
    """
    n, left = len(weights), len(outputs)
    build = ["^!.v"]
    for k, bit in enumerate(outputs):
        build.append("!" + ("." * k + "v!^." if bit == "0" else ""))
    build.append("^.v")
    for i, weight in enumerate(weights, start=1):
        if not weight:
            build.append(",," + "v" * (i < n))
            continue
        left -= abs(weight)
        climb, descend = "^" * (i + 1) + ".v", "^." + "v" * (i + 1)
        front = climb + "," * abs(weight) + descend
        back = climb + "." * left + "," * abs(weight) + descend
        one, zero = (front, back) if weight > 0 else (back, front)
        build.append("[,,v" + one + "^!!.],[,v" + zero + "^!.]," + "v" * (i < n))
    build.append("^" * n + ",v[,!!],")
    return layout_fragments((*load_chain(n), "".join(build)))


def _tree(truth_table: str) -> TemplateLayout:
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    prefix = load_chain(n)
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
    body = cancel("".join(chunks))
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
