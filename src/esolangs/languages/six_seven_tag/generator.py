"""67tag Boolean program generator: a next-zero tree into shared leaves, three passes.

The starting queue is ``6 x1 .. xn``.  Instruction 0 is ``/``: every pass
skips by the queue's front item.  Once a pass has dequeued every item it
started with, ``v /`` (enqueue v, dequeue it) is a forward jump of v.

- 1..6, ``J 0 /`` and ``J 1 /``: the answer regions.  ``[0]`` and ``[1]``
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
  ``/ J 0 / J 1 /``.
- Shared table (k >= 1): the tree reads the first n-k inputs only, and
  pass 1 turns each of the last k into the odd skip 2**(k-i+1) - 1 (after
  the sentinel).  A tree leaf enqueues an even L, and the tree alternates
  ``/ x``, so the suffix skips land on ``/`` each and L's pop lands on
  answer leaf start + m, m the suffix read as zeros: one run of answer
  leaves serves every prefix whose 2**k answers it holds.  The run is a
  de Bruijn sequence of order 2**k, or the distinct sub-tables overlapped
  greedily; k = 1..4 and both runs are raced with the tree above.

Size:
    O(T): at most the tree's 2T instructions; a hop spans its answer's gap,
    so the digits sum to T log(L/T) at most for a program of length L,
    O(T).  3 passes of program length each.
    n=4 parity: 105 chars, n=10 random 1847: 1,681 chars,
    n=12 random 1847: 4,392 chars.

Decisions:
    The next-zero tree over a binary one (``/ [1-subtree] / [0-subtree]``,
    exits every fifth level): one read per run of 1s, not per input, so 2T
    instructions, not 3T; n=10 random 1847 9,874 -> 4,239, 12 tables 0.43
    at n=8..14, none longer.  Leaves chained over hops to the root's exits:
    the root only 6,733 at n=10, 28,257 at n=12 (T log T).  Repeated subtrees
    are not shared: a node reaches R_j by S_j, which pass 1 fixes per input,
    so two nodes cannot reach one subtree.  The shared table shares them at
    the leaves instead: a pointer's L, not pass 1, picks where its answers
    start; random 0.452 at n=8 (48 tables), 0.395 at 10, 0.264 at 12,
    0.229 at 14, 12 tables 0.316 / 0.188 / 0.140 at n=8 / 10 / 12, all 36
    shorter.  A merged if-then-else tree (each
    node reads one item before and one after its subtree) gets the after items
    back in reverse order from a FIFO and fails every table with n >= 2.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.six_seven_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_SLASH = -1
_FALSE, _TRUE = 0, 1
#: A leaf hops to the next leaf of its answer, else to the root's exit (see
#: Decisions).
_CHAIN = True
#: Race pointers into one shared run of answer leaves (see Decisions).
_SHARED = True


def six_seven_tag(truth_table: str) -> str:
    """Build a 67tag template whose repeated queue is 0 or 1 by the row."""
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


def _debruijn(order: int) -> str:
    """Return the linear binary de Bruijn sequence of ``order`` (FKM)."""
    a = [0] * (order + 1)
    seq: list[int] = []

    def db(t: int, p: int) -> None:
        if t > order:
            if order % p == 0:
                seq.extend(a[1 : p + 1])
        else:
            a[t] = a[t - p]
            db(t + 1, p)
            for j in range(a[t - p] + 1, 2):
                a[t] = j
                db(t + 1, t)

    db(1, 1)
    s = "".join(map(str, seq))
    return s + s[: order - 1]


def _starts(run: str, width: int) -> dict[str, int]:
    """Map each ``width``-long window of ``run`` to its first start."""
    first: dict[str, int] = {}
    for i in range(len(run) - width + 1):
        first.setdefault(run[i : i + width], i)
    return first


def _greedy(subs: list[str], width: int) -> str:
    """Overlap the distinct sub-tables in first-use order, each at its best overlap."""
    run = ""
    seen: set[str] = set()
    for w in subs:
        if w in seen:
            continue
        ov = next(o for o in range(width - 1, -1, -1) if o == 0 or run.endswith(w[:o]))
        old = len(run)
        run += w[ov:]
        # The windows ending in the new characters, so ``seen`` is every window.
        for i in range(max(0, old - width + 1), len(run) - width + 1):
            seen.add(run[i : i + width])
    return run


def _shared_program(truth_table: str, k: int, run_kind: str) -> list[int]:
    """Return the instructions of the shared-table route, ``/`` as -1."""
    n = _validate_truth_table(truth_table)
    p, width = n - k, 1 << k
    # A prefix's sub-table, indexed by m = width-1 - the suffix's value.
    subs = [
        "".join(truth_table[pre * width + width - 1 - m] for m in range(width))
        for pre in range(1 << p)
    ]
    run = _debruijn(width) if run_kind == "db" else _greedy(subs, width)
    head = [_SLASH, 0, _FALSE, _SLASH, 0, _TRUE, _SLASH, 0, 0]
    for j in range(1, p + 1):
        head += [_SLASH, (1 << (p + 1 - j)) - 1]
    head += [0]
    for i in range(1, k + 1):
        head += [_SLASH, 2 * (1 << (k - i)) - 1]
    head += [_SLASH]
    end1 = len(head)
    pointers: list[tuple[int, int]] = []  # (position, prefix)
    tree: list[int] = []

    def node(i: int, pre: int) -> None:
        tree.append(_SLASH)
        pointers.append((end1 + len(tree), pre))
        tree.append(0)
        for j in range(p, i - 1, -1):
            node(j + 1, pre & ~(1 << (p - j)))

    node(1, (1 << p) - 1)
    run_start = end1 + len(tree)
    leaves = [_SLASH, 0] * len(run)
    out = [*head, *tree, *leaves, _SLASH, 0, _FALSE, _SLASH, 0, _TRUE, _SLASH]
    size = len(out)
    for q in (1, 4, size - 6, size - 3):
        out[q] = size - (q + 3)
    out[7], out[8] = size - end1, end1 - 1
    target = [size - 6, size - 3]
    for idx in range(len(run) - 1, -1, -1):
        q = run_start + 2 * idx + 1
        out[q] = target[int(run[idx])] - (q + 2)
        if _CHAIN:
            target[int(run[idx])] = q
    starts = _starts(run, width)
    for q, pre in pointers:
        # Even, so the suffix's odd skips land on the run's / and L's pop on a leaf.
        out[q] = run_start + 2 * starts[subs[pre]] + 1 - q - 2
    return out


def _source(n: int, program: list[int]) -> TemplateLayout:
    body = " ".join("/" if c == _SLASH else str(c) for c in program)
    slots: list[str | InputSlot] = []
    for _ in range(n):
        slots += [" ", _INPUT]
    return layout_fragments(("6", *slots, "|" + body))


def _layout(truth_table: str) -> TemplateLayout:
    n = _validate_truth_table(truth_table)
    best = _source(n, _program(truth_table))
    if not _SHARED:
        return best
    for k in range(1, min(4, n) + 1):
        # The order-16 de Bruijn run is 65,551 leaves: never shorter below n=18.
        for run_kind in ("db", "greedy") if k < 4 or n >= 18 else ("greedy",):
            lay = _source(n, _shared_program(truth_table, k, run_kind))
            if len(lay.source) < len(best.source):
                best = lay
    return best


def six_seven_tag_request(request: GenerationRequest) -> TemplateLayout:
    """Emit source through the declared generation request interface."""
    return _layout(request.table)
