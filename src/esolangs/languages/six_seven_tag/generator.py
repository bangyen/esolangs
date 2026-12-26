"""67tag Boolean program generator: a decision tree reached by skips, three passes.

The starting queue is ``6 x1 .. xn``.  Instruction 0 is ``/``: every pass
skips by the queue's front item.  Once a pass has dequeued every item it
started with, ``v /`` (enqueue v, dequeue it) is a forward jump of v.

- 1..6, ``J 0 /`` and ``J 3 /``: the answer regions.  ``[0]`` and ``[3]``
  dispatch to their own, re-enqueue the answer and jump to the end: a fixed
  point, the same pair for every table.
- Pass 1 (token 6): ``tau t2``, then ``/ S 0`` an input, so 0 becomes
  ``S 0`` and 1 becomes ``0``; ``/`` reads tau to the end.
- Pass 2 (token t2): node i is ``/ [1-subtree] / [0-subtree]``.  ``0``
  enters the 1-subtree; ``S 0`` skips it onto the middle ``/``, whose 0
  enters the 0-subtree.  The queue is empty after the last read, so a leaf is
  ``v /`` to an exit for its answer.  Every fifth level up from the leaves
  (and the root) ends its node with exits ``E0 E1``; a leaf hops to the
  nearest such ancestor's, each ``E`` is ``v /`` to the next one's, and the
  root's are the answer regions' ``J a /``.

Size:
    O(T): a hop spans at most five levels, so its literal has O(1) digits;
    about 9.6 characters a row.  3 passes of program length each.
    n=4 parity: 209 chars, n=10 random 1847: 9,874 chars,
    n=12 random 1847: 39,171 chars.

Decisions:
    Exits every fifth level: at n=10 random 1847, every level 17,667 chars
    (each node pays 4 relay instructions), the root only 11,118 (each leaf a
    log T-digit hop, T log T); every k from 1 to n at n=8..16, five is the
    least at each.  Repeated subtrees are not shared: until the last input
    is read the front item is an input's encoding, whose skip pass 1 fixes
    per level, so two nodes of a level cannot reach one subtree.  A merged
    if-then-else tree (each node reads one item before and one after its
    subtree) gets the after items back in reverse order from a FIFO and
    fails every table with n >= 2.
"""

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.template import InputSlot, TemplateLayout, layout_fragments
from esolangs.languages.six_seven_tag.descriptor import PAIR

_INPUT = InputSlot(1, PAIR)
_SLASH = -1
_FALSE, _TRUE = 0, 3
#: Levels between exits, counted from the leaves (see Decisions).
_RELAY = 5

#: A placeholder until positions are known: ``(kind, label)``.
type _Pending = tuple[str, int]


def six_seven_tag(truth_table: str) -> str:
    """Build a 67tag template whose repeated queue is 0 or 3 by the row."""
    return _layout(truth_table).source


def _program(truth_table: str) -> list[int]:
    """Return the instructions, ``/`` as -1."""
    n = _validate_truth_table(truth_table)

    def relay(i: int) -> bool:
        return i == 1 or (n + 1 - i) % _RELAY == 0

    # S[i]: the node for input i, both subtrees and any exits; a leaf is 2.
    span = [0] * (n + 2)
    span[n + 1] = 2
    for i in range(n, 0, -1):
        span[i] = 2 * span[i + 1] + 2 + 4 * relay(i)
    prog: list[int | str | _Pending] = [
        *("/", ("end", 0), _FALSE, "/", ("end", 0), _TRUE, "/")
    ]
    pass1 = len(prog)
    prog += [("tau", 0), ("t2", 0)]
    for i in range(1, n + 1):
        prog += ["/", span[i + 1], 0]
    prog.append("/")
    end1 = len(prog)
    labels = 0

    def region(i: int, row: int, e0: int, e1: int) -> list[int | str | _Pending]:
        nonlocal labels
        if i == n + 1:
            return [("hop", e1 if truth_table[row] == "1" else e0), "/"]
        if relay(i):
            m0, m1 = labels, labels + 1
            labels += 2
        else:
            m0, m1 = e0, e1
        out: list[int | str | _Pending] = [
            "/",
            *region(i + 1, 2 * row + 1, m0, m1),
            "/",
            *region(i + 1, 2 * row, m0, m1),
        ]
        if i == 1:  # the root's exits are the answers
            ends: list[int | str | _Pending] = [("lab", m0), ("end", 0), _FALSE, "/"]
            return [*out, *ends, ("lab", m1), ("end", 0), _TRUE, "/"]
        if not relay(i):
            return out
        return [*out, ("lab", m0), ("hop", e0), "/", ("lab", m1), ("hop", e1), "/"]

    prog += region(1, 0, -1, -1)
    at: dict[int, int] = {}
    clean: list[int | str | _Pending] = []
    for item in prog:
        if isinstance(item, tuple) and item[0] == "lab":
            at[item[1]] = len(clean)
        else:
            clean.append(item)
    size = len(clean)
    out = []
    for p, item in enumerate(clean):
        if item == "/":
            out.append(_SLASH)
        elif isinstance(item, tuple):
            kind, label = item
            if kind == "end":  # ``J a /``: the / two later lands on the end
                out.append(size - (p + 3))
            elif kind == "hop":  # ``v /`` lands on p + 2 + v
                out.append(at[label] - (p + 2))
            elif kind == "tau":
                out.append(size - end1)
            else:  # t2: the dispatch at 0 lands on pass 2's first node
                out.append(end1 - 1)
        else:
            assert isinstance(item, int)
            out.append(item)
    assert pass1 - 1 == 6
    assert size == span[1] + 3 * n + 12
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
