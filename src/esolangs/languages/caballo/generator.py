"""Caballo Boolean program generator: the wiki's conditional, as a signed sum.

The inputs are the stack, the first on top.  ``dp`` keeps a positive top and
pops it; ``(p+dp-)`` subtracts those stacks from the popped input, keeping
just the zero rows.  A tree of these selectors leaves the empty stack, printed
``[]``, for a 0 and one ``i`` on it, ``[1]``, for a 1.  A constant subtable
pops what is left (``p`` per level); a node whose halves agree pops its input
untested.

Where shorter, :func:`paired_lookup` stores the table's runs of two rows a
step, :func:`summed_lookup` the runs by a sum of the inputs at weights of
either sign (``a < b`` on six bits each 3,070 -> 407 chars), and :func:`walk`
walks a table few states answer.

Size:
    32, 62 and 105 chars at most at n=2..4, 27T/8+16n-14 from n=5 (the
    paired lookup); n=10 and: 70 chars, n=10 random 1847: 2,774 chars,
    n=10 parity walked: 81 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, constant_span_test
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at, signed_sum
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def _test(zero: str, one: str) -> str:
    """Pop an input and go on as ``one`` where it is set, else as ``zero``."""
    return f"p{one}" if zero == one else f"(dp{one}+(p+dp-){zero})"


def caballo(truth_table: str) -> str:
    """Build a Caballo program printing ``[1]`` or ``[]`` for each row."""
    n = _validate_truth_table(truth_table)
    constant = constant_span_test(truth_table)

    def node(depth: int, start: int) -> str:
        size = 1 << (n - depth)
        if size == 1 or constant(start, start + size):
            return "p" * (n - depth) + "i" * int(truth_table[start])
        return _test(node(depth + 1, start), node(depth + 1, start + size // 2))

    return node(0, 0)


def _finish(selected: str, n: int) -> str:
    """Turn ``[]`` weighing the row's answer into ``[1]`` or ``[]``."""
    return f"({selected}(i+-)+{'p' * n})"


#: ``[a, b, ...] -> [2a + b, ...]``: the wiki's Addition, adding twice.
_HORNER = "[d2ii2](1+di-)p"

#: By the change in a pair of rows, the branch making it.  It leaves the kept
#: input b on ``p``, b + 1 on ``pi``, b - 1 where b = 1 on ``pd`` and 0 on
#: ``pp``; 0 counts +1, 1 counts -1 and 2 nothing.
_PAIR = {
    (1, -1): "p",
    (-1, 1): "p-",
    (-1, 0): "pi",
    (1, 0): "pi-",
    (0, 1): "pd",
    (0, -1): "pd-",
    (1, 1): "pp",
    (-1, -1): "pp-",
}


def _forks(steps: Sequence[tuple[int, str]]) -> str:
    """Return forks taking each ``(j, branch)`` where the top is at least ``j``.

    One arm takes the branch at ``top - j``, the other ``d``-steps to the next
    ``j``, dropping every stack below it.
    """
    walk, at = "", 0
    for j, branch in steps[:-1]:
        walk += f"{'d' * (j - at)}({branch}+"
        at = j
    j, branch = steps[-1]
    return walk + "d" * (j - at) + branch + ")" * (len(steps) - 1)


def paired_lookup(truth_table: str) -> str | None:
    """Fold the essential inputs but the last into r and walk pairs of rows.

    Each input after the first adds by :data:`_HORNER`; an ignored one is
    popped.  The last stays under r, and a step's branch comes from
    :data:`_PAIR`; ``(1+d-)(1+di-)`` then sums the counts on ``[]``.  The table
    needs two essential inputs.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if len(kept) < 2:
        return None
    entries = read_at(truth_table, kept, n)
    fold = ""
    for i in range(n):
        if i < kept[0]:
            fold += "p"
        elif i not in kept:
            fold += "2p" if i < kept[-1] else "3p2"
        elif i not in {kept[0], kept[-1]}:
            fold += _HORNER
    pairs = [(0, 0), *zip(*[map(int, entries)] * 2, strict=True)]
    steps = [
        (j, _PAIR[new[0] - old[0], new[1] - old[1]])
        for j, (old, new) in enumerate(pairwise(pairs))
        if old != new
    ]
    # ``pp`` leaves a zero of its own at the bottom of the stack.
    return _finish(f"{fold}{_forks(steps)}(1+d-)(1+di-)", n)


def _add(k: int) -> str:
    """``[a, x, ...] -> [a + kx, ...]`` for a bit x; a negative k lifts a by -k."""
    if k > 0:
        return f"2(p+dp({'i' * k}+-))"
    return f"{'i' * -k}2(p+dp({'d' * -k}+-))" if k else "2p"


def summed_lookup(truth_table: str) -> str | None:
    """Walk the runs of the answers by a sum of the inputs, or None without one.

    Where a run of ones starts ``p`` leaves ``[]`` with weight +1, and where one
    ends ``p-`` with -1.
    """
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    signed = signed_sum(read_at(truth_table, used, n), len(used))
    if signed is None:
        return None
    weights = dict(zip(used, signed.weights, strict=True))
    steps = [
        (j, "p" if new == "1" else "p-")
        for j, (old, new) in enumerate(pairwise("0" + signed.outputs))
        if old != new
    ]
    return _finish(
        "q" + "".join(_add(weights.get(i, 0)) for i in range(n)) + _forks(steps), n
    )


def _mapped(targets: Sequence[int]) -> str:
    """Return the text that takes a top ``s`` to ``targets[s]``, below a sum."""
    high = len(targets) - 1
    while high and targets[high - 1] == targets[high]:
        high -= 1
    text = "pq" + "i" * targets[high]
    for target in targets[:high][::-1]:
        text = f"((1+di-){'i' * target}+d{text})"
    return text


def walk(truth_table: str) -> str | None:
    """Walk a state machine over the inputs, one loop round an input.

    The stack holds the state and above it the inputs left.  A round of
    ``[...]`` takes 1 off that count, which drops a stack at 0, sorts the stacks
    by their next input and maps the state by it.  The loop sums the stacks after
    every number of rounds, and only those with no input left are kept.
    """
    n = _validate_truth_table(truth_table)
    if (found := machine(truth_table)) is None:
        return None
    zero, one = (
        _mapped([found.start if to is None else to for to in half])
        for half in found.moves
    )
    loop = f"[d23((p+dp-)2{zero}+dp2{one})2](p+dp-)"
    ending = _mapped([int(bool(answer)) for answer in found.answers])
    return f"q{'i' * found.start}q{'i' * n}{loop}{ending}"


def caballo_request(request: GenerationRequest) -> Program:
    """Emit the shortest of the tree, the two lookups and the walk."""
    table = request.table
    if len(set(table)) == 1:
        return caballo(table)
    others = paired_lookup(table), summed_lookup(table), walk(table)
    return min([caballo(table), *filter(None, others)], key=len)
