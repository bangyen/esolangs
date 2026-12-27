"""67tag Boolean program generator: a next-zero tree reached by skips, three passes.

The starting queue is ``6 x1 .. xn``.  Instruction 0 is ``/``: every pass
skips by the queue's front item.  Once a pass has dequeued every item it
started with, ``v /`` (enqueue v, dequeue it) is a forward jump of v.

- 1..6, ``J 0 /`` and ``J 3 /``: the answer regions.  ``[0]`` and ``[3]``
  dispatch to their own, re-enqueue the answer and jump to the end: a fixed
  point, the same pair for every table.
- Pass 1 (token 6): ``tau t2``, then ``/ S_i`` an input, so 0 becomes
  ``S_i`` and 1 nothing; then the sentinel ``0`` and ``/`` reads tau to the
  end.
- Pass 2 (token t2): node(i) is ``/ R_{n+1} R_n .. R_i``.  Its ``/`` pops
  S_j for the first 0 at j >= i, or the sentinel, and lands on R_j:
  node(j+1), whose inputs i..j are known.  R_{n+1}, all remaining inputs
  1, is a leaf.  node(i) is 2**(n+2-i) long, so S_j = 2**(n+1-j) - 1 at
  every level.  The queue is empty after a leaf's read, and a ``/`` follows
  every leaf, so a leaf is one literal: a hop to the next leaf of its answer,
  which enqueues and dequeues its own hop, or from the last to the root's
  ``/ J 0 / J 3 /``.

Size:
    O(T): 2T instructions; a hop spans its answer's gap, so the digits sum
    to T log(L/T) at most for a program of length L, O(T).  About 4.1
    characters a row.  3 passes of program length each.
    n=4 parity: 130 chars, n=10 random 1847: 4,239 chars,
    n=12 random 1847: 16,646 chars.

Decisions:
    The next-zero tree over a binary one (``/ [1-subtree] / [0-subtree]``,
    exits every fifth level): one read per run of 1s, not per input, so 2T
    instructions, not 3T; n=10 random 1847 9,874 -> 4,239, 12 tables 0.43
    at n=8..14, none longer.  Leaves chained over hops to the root's exits:
    the root only 6,733 at n=10, 28,257 at n=12 (T log T).  Repeated subtrees
    are not shared: a node reaches R_j by S_j, which pass 1 fixes per input,
    so two nodes cannot reach one subtree.  A merged if-then-else tree (each
    node reads one item before and one after its subtree) gets the after items
    back in reverse order from a FIFO and fails every table with n >= 2.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.six_seven_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_SLASH = -1
_FALSE, _TRUE = 0, 3
#: A leaf hops to the next leaf of its answer, else to the root's exit (see
#: Decisions).
_CHAIN = True


def six_seven_tag(truth_table: str) -> str:
    """Build a 67tag template whose repeated queue is 0 or 3 by the row."""
    return _layout(truth_table).source


def _program(truth_table: str) -> list[int]:
    """Return the instructions, ``/`` as -1."""
    n = _validate_truth_table(truth_table)
    # node(i) is 2**(n+2-i) long and R_k = node(k+1) for k <= n, so R_j sits
    # 2**(n+1-j) - 1 past a node's / at every level.
    head = [_SLASH, 0, _FALSE, _SLASH, 0, _TRUE, _SLASH, 0, 0]
    for j in range(1, n + 1):
        head += [_SLASH, (1 << (n + 1 - j)) - 1]
    head += [0, _SLASH]
    end1 = len(head)
    # (position, answer) of every leaf, in program order.
    leaves: list[tuple[int, int]] = []
    tree: list[int] = []

    def node(i: int, row: int) -> None:
        # ``row`` has inputs i..n at 1: the leaf R_{n+1}.  R_j clears input j.
        tree.append(_SLASH)
        leaves.append((end1 + len(tree), int(truth_table[row])))
        tree.append(0)
        for j in range(n, i - 1, -1):
            node(j + 1, row & ~(1 << (n - j)))

    node(1, (1 << n) - 1)
    out = [*head, *tree, _SLASH, 0, _FALSE, _SLASH, 0, _TRUE, _SLASH]
    size = len(out)
    for p in (1, 4, size - 6, size - 3):  # ``J a /``: the / two later lands on the end
        out[p] = size - (p + 3)
    out[7], out[8] = size - end1, end1 - 1  # tau, and t2 onto pass 2's first node
    # ``v /`` lands on p + 2 + v: the next leaf of the answer, which enqueues
    # and dequeues its own hop, or the root's ``J a``.
    target = [size - 6, size - 3]
    for p, answer in reversed(leaves):
        out[p] = target[answer] - (p + 2)
        if _CHAIN:
            target[answer] = p
    assert len(tree) == 1 << (n + 1)
    return out


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    body = " ".join("/" if c == _SLASH else str(c) for c in _program(truth_table))
    slots: list[str | InputSlot] = []
    for _ in range(n):
        slots += [" ", _INPUT]
    return layout_fragments(("6", *slots, "|" + body))


def six_seven_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
