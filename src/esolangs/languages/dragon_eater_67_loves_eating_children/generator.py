"""!dragon!eater!67!loves!eating!children! template: a queue chain, then a flag tree.

The template builds a chain inside the start queue S: ``W_i = [M_i, F_i,
W_i+1]`` with ``W_n = [M_n, F_n, L]``.  F is ``[E]``; M is ``[E]`` emptied by
the input setter ``,`` for 0 or kept by ``.`` for 1.  A node in ``W_i``
tests M with ``[``, F with a second ``[``, enters ``W_i+1`` for the chosen
child and leaves ``W_i = [W_i+1]``; equal halves drop M and F untested.  A leaf
of 1 marks L.  The tail walks to ``W_n`` and back up to ``W_1``, S's front,
where every layout ends the cursor (``Pointer: 1``): W_1 is left empty for 1,
an empty queue behind it, and holding one empty queue for 0, and nothing else,
so every row ends on ``Queue: [[][]]`` or ``Queue: [[[]]]``, one width; the
answer is the character after ``[[``, ``]`` for 1 and ``[`` for 0.

Two more layouts race the tree.  The first inputs pick a chunk, a queue of items,
an answer each, made from the last chunk's by keeping, dropping, swapping and
doubling them; the inputs count the chunk's index and the item's in two queues,
each doubling the count and adding its bit, one loop rotates the chunk by the
item's, and the answer is its front item (:mod:`.chunks`); a fixed cleanup
after each reader drops what the row left (:data:`.chunks.EMPTY_FIRST`).  A table
few states answer takes one loop over the inputs (:mod:`.walk`): n=12 two adjacent
ones 273 chars, and six more an input.

Size:
    O(T) text and generation.  n=4 parity: 94 chars;
    n=10 random 1847: 1,065 chars; n=12 random 1847: 3,840 chars.

Decisions:
    The page leaves ``:`` copy-or-share open; no program here enters a queue
    ``:`` doubled, moves above S or dequeues an empty queue.

    The answer is one character, the shortest pair the dump prints: after
    ``Queue: [[``, W_1 closes (``]``) when empty and opens (``[``) when it holds
    a queue.  It was ``[]`` and ``[[``, both characters, until 2026-12-29.  Two
    queues below S are the fewest that nest two ways, so ``[[][]]`` and
    ``[[[]]]`` are the shortest two dumps of one width (``[[]]`` until 2026-12-30).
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
    """Return the shortest of the tree, the chunk lookup and the walk.

    Each ends in S's front, the answer: empty for 1, filled for 0.
    """
    n = len(truth_table).bit_length() - 1
    layouts = [_tree(truth_table), *filter(None, [_constant(truth_table, n)])]
    if len(set(truth_table)) > 1:
        found = (chunk_dragon(truth_table, n), walk_dragon(truth_table, n))
        layouts += filter(None, found)
    return min(layouts, key=lambda layout: len(layout.source))


def _constant(truth_table: str, n: int) -> TemplateLayout | None:
    """Empty W_1, S's front, and give it, or S for a 1, one empty queue."""
    if len(set(truth_table)) > 1:
        return None
    if truth_table[0] == "1":
        return layout_fragments(("!", *load_chain(n), ",,,"))
    return layout_fragments((*load_chain(n), ",,,!"))


def _tree(truth_table: str) -> TemplateLayout:
    """Mark L at the 1s, and end in W_1.

    Every W left holds its child at the front, and W_1 gets a spare E.  A
    marked L is swapped for an empty queue, for ``]``, W_1 loses the
    spare and S gains one; back in W_1, ``,`` drops W_2, leaving the spare E for
    a 0 and W_1 empty for a 1.
    """
    n = len(truth_table).bit_length() - 1
    up, down = "^" * (n - 1), "v" * (n - 1)
    tree = fork(truth_table, n, lambda answer: "!" * int(answer))
    tail = "!" + down + "[,!" + up + ".,^!v" + down + "]" + up + ","
    return layout_fragments((*load_chain(n), tree + tail))


def dragon_eater_67_loves_eating_children_request(
    request: GenerationRequest,
) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
