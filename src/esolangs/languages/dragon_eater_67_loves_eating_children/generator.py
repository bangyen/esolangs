"""!dragon!eater!67!loves!eating!children! template: a queue chain, then a flag tree.

The template builds a chain inside the start queue S: ``W_i = [M_i, F_i,
W_i+1]`` with ``W_n = [M_n, F_n, L]``.  F is ``[E]``; M is ``[E]`` emptied by
the input setter ``,`` for 0 or kept by ``.`` for 1.  A node in ``W_i``
tests M with ``[``, F with a second ``[``, enters ``W_i+1`` for the chosen
child and leaves ``W_i = [W_i+1]``.  A leaf marks L.  The tail walks to
``W_n`` and, iff L is marked, leaves S holding one empty queue: the dump
``[[]]`` is 1 and ``[[[...`` is 0.

A constant subtree in ``W_i`` takes the shorter of two equivalent forms: drop M
and F at each level, or discard ``W_i``'s contents and rebuild the chain.
Equal halves skip the tests.  Generation and source are O(T).

Size:
    11T + 19n - 18 chars at most for n>=2, 25 at n=1;
    n=4 parity: 218 chars, n=10 random 1847: 8,965 chars.

Decisions:
    The page leaves ``:`` copy-or-share open; no program here emits ``:``
    or ``;``, moves above S or dequeues an empty queue.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.dragon_eater_67_loves_eating_children.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)


def dragon_eater_67_loves_eating_children(truth_table: str) -> str:
    """Return a template whose final dump answers ``truth_table`` for its inputs."""
    return _layout(truth_table).source


#: A last-level node in ``W_n = [M, F, L]`` by its (zero, one) rows: the tail
#: reads ``W_n``'s front, and M, F and L are the input, non-empty and empty.
_LAST = {(0, 0): "..", (1, 1): ",", (0, 1): "", (1, 0): "[,,!],"}


def _constant(bit: int, levels: int) -> str:
    """Leave the current ``W`` a chain ``levels`` deep whose last front answers ``bit``.

    ``levels`` counts the ``W`` queues from this one down to ``W_n``.
    """
    m = levels - 1
    drop = ",,v" * m + _LAST[bit, bit] + "^" * m
    rebuild = ",,," + "!v" * m + ("!v!^" if bit else "!") + "^" * m
    return _cancel(min(drop, rebuild, key=len))


def _cancel(source: str) -> str:
    """Drop ``v^`` pairs: entering the front queue and leaving it is a no-op."""
    return source.replace("v^", "")


def _layout(truth_table: str) -> TemplateLayout:
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    prefix: list[str | InputSlot] = ["!v"]
    for i in range(n):
        # W = [M]; set M; enqueue F, rotate it ahead to fill it; W = [M, F].
        prefix += ["!v!", _INPUT, "^!.v!^."]
        prefix.append("!..v" if i < n - 1 else "!")
    prefix.append("^." * (n - 1))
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
