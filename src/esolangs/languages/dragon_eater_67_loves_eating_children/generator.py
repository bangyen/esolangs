"""!dragon!eater!67!loves!eating!children! template: a queue chain, then a flag tree.

The template builds a chain inside the start queue S: ``W_i = [M_i, F_i,
W_i+1]`` with ``W_n = [M_n, F_n, L]``.  F is ``[E]``; M is ``[E]`` emptied by
the input setter ``,`` for 0 or kept by ``.`` for 1.  A node in ``W_i``
tests M with ``[``, F with a second ``[``, enters ``W_i+1`` for the chosen
child and leaves ``W_i = [W_i+1]``; equal halves drop M and F untested.  A leaf
of 1 marks L.  The tail walks to ``W_n`` and, iff L is marked, leaves S holding
one empty queue: the dump ``[[]]`` is 1 and ``[[[...`` is 0.

Two more layouts race the tree.  The first inputs pick a chunk, a queue of items
holding two answers each as a count, rewritten in place from chunk to chunk; the
next drop half the items each, and the last adds to the one left
(:mod:`.chunks`).  A table few states answer takes one loop over the inputs
(:mod:`.walk`): n=12 two adjacent ones 259 chars against 4,852, and six more an
input.

Size:
    O(T) text and generation.  n=4 parity: 157 chars;
    n=10 random 1847: 2,343 chars; n=12 random 1847: 8,488 chars.

Decisions:
    The page leaves ``:`` copy-or-share open; no program here emits ``:``
    or ``;``, moves above S or dequeues an empty queue.
"""

from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.chunks import (
    chunk_dragon,
    fork,
    load_chain,
)
from esolangs.languages.dragon_eater_67_loves_eating_children.walk import walk_dragon


def _layout(truth_table: str) -> TemplateLayout:
    """Return the shortest of the tree, the chunk lookup and the walk."""
    n = len(truth_table).bit_length() - 1
    layouts = [_tree(truth_table), *filter(None, [_constant(truth_table, n)])]
    if len(set(truth_table)) > 1:
        found = (chunk_dragon(truth_table, n), walk_dragon(truth_table, n))
        layouts += filter(None, found)
    return min(layouts, key=lambda layout: len(layout.source))


def _constant(truth_table: str, n: int) -> TemplateLayout | None:
    """Drop M and F at each level and mark L, if there is one answer."""
    if len(set(truth_table)) > 1:
        return None
    last = "," if truth_table[0] == "1" else ".."
    body = ",,v" * (n - 1) + last + "[" + "^" * n + "!,]"
    return layout_fragments((*load_chain(n), body))


def _tree(truth_table: str) -> TemplateLayout:
    n = len(truth_table).bit_length() - 1
    tree = fork(truth_table, n, lambda answer: "!" * int(answer))
    # Every W left holds its child at the front.
    tail = "v" * (n - 1) + "[" + "^" * n + "!,]"
    return layout_fragments((*load_chain(n), tree + tail))


def dragon_eater_67_loves_eating_children_request(
    request: GenerationRequest,
) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
