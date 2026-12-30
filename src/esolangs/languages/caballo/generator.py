"""Caballo Boolean program generator: the wiki's conditional, as a signed sum.

The inputs are the stack, the first on top.  ``dp`` keeps a positive top and
pops it; ``(p+dp-)`` subtracts those stacks from the popped input, keeping
just the zero rows.  A tree of these selectors leaves the empty stack for a 0
and one ``i`` on it for a 1, and a last ``i`` prints ``[1]`` or ``[2]``: the
page drops bottom zeros, so both answers are one nonzero value.  A constant
subtable pops what is left (``p`` per level); a node whose halves agree pops
its input untested.  :func:`shifted_tree` writes the 1 or 2 at its leaves
instead, a last-level ``01`` node a lone ``i`` on its input; the shorter tree
ships.

Where shorter, :func:`segment_lookup` stores the table a character a row (n=12
random 10,452 -> 4,815 chars, 2026-12-26), :func:`looped_lookup` the same with
its fold one counted loop (random n=8 0.878, 2026-12-27), :func:`summed_lookup`
the runs by a sum of the inputs at weights of either sign (``a < b`` on six bits
each 4,822 -> 407 chars, 2026-12-26), and :func:`walk` walks a table few states
answer.

Size:
    O(T), about 1.1 chars a row (the segments); n=10 and: 70 chars,
    n=10 random 1847: 1,290 chars, n=10 parity walked: 81 chars.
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
    """Build a Caballo program printing ``[2]`` or ``[1]`` for each row."""
    n = _validate_truth_table(truth_table)
    constant = constant_span_test(truth_table)

    def node(depth: int, start: int) -> str:
        size = 1 << (n - depth)
        if size == 1 or constant(start, start + size):
            return "p" * (n - depth) + "i" * int(truth_table[start])
        return _test(node(depth + 1, start), node(depth + 1, start + size // 2))

    return node(0, 0) + "i"


def shifted_tree(truth_table: str) -> str:
    """Build the tree with each leaf writing its answer plus one.

    A last-level node of ``01`` holds its input alone, so one ``i`` takes it
    to the answer plus one untested.
    """
    n = _validate_truth_table(truth_table)
    constant = constant_span_test(truth_table)

    def node(depth: int, start: int) -> str:
        size = 1 << (n - depth)
        if size == 1 or constant(start, start + size):
            return "p" * (n - depth) + "i" * (int(truth_table[start]) + 1)
        if truth_table[start : start + size] == "01":
            return "i"
        return _test(node(depth + 1, start), node(depth + 1, start + size // 2))

    return node(0, 0)


def _tree(truth_table: str) -> str:
    """Return the shorter of the two trees, :func:`caballo` on a tie."""
    return min(caballo(truth_table), shifted_tree(truth_table), key=len)


def _finish(fold: str, selected: str, depth: int) -> str:
    """Turn ``[]`` weighing the row's answer into ``[2]`` or ``[1]``.

    ``fold`` leaves one stack ``depth`` deep, which the second branch pops.
    """
    return f"{fold}({selected}(i+-)+{'p' * depth})i"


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


#: Keep the stacks with a 0 on top, and pop it.
_ZERO = "(p+dp-)"

#: Inputs picking a row of a segment, whose stacks a run holds at once.
_LOW = 8


def _segment(rows: str) -> str:
    """Push the runs of ones between the zeros of ``rows`` under the top.

    The first run ends up highest.  A swap brings the top back over at most
    eight pushes, the last of them going deepest.
    """
    runs = [len(run) for run in rows.split("0")]
    text = ""
    for end in range(len(runs), 0, -8):
        *rest, deepest = runs[max(0, end - 8) : end]
        text += "".join("q" + "i" * run for run in (*rest[::-1], deepest))
        text += str(len(rest) + 2)
    return text


def segment_lookup(truth_table: str) -> str | None:
    """Push the table's segment of the row, a character a row, and count down it.

    The inputs fold into the segment's number ``h`` and the row in it, ``r``,
    each new one adding to twice the last.  A walk over ``h`` pushes one segment
    under ``r``.  A round of the loop takes 1 off ``r`` and passes one row: a 1
    takes 1 off the run on top, a 0 pops it.  Row ``r`` is then a 1 where the run
    left is positive.  The table needs two essential inputs.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if len(kept) < 2:
        return None
    table = read_at(truth_table, kept, n)
    low = min(_LOW, len(kept) - 1)
    fold = ""
    for i in range(n):
        if i < kept[0]:
            fold += "p"
        elif i < kept[-low]:
            fold += (f"[d2ii2]{_ZERO}" if i in kept else "2p") * (i > kept[0])
        elif i == kept[-low]:
            fold += "2"
        else:
            fold += f"[d3ii3]{_ZERO}2" if i in kept else "3p2"
    return _count_down(f"{fold}2", table, low)


def _count_down(fold: str, table: str, low: int) -> str:
    """Walk ``h`` to its segment of ``table``, pass ``r`` rows and answer.

    ``fold`` leaves ``r`` on top of ``h``, the last ``low`` inputs in ``r``.
    """
    size = 1 << low
    *segments, last = (
        _ZERO + _segment(table[at : at + size]) for at in range(0, len(table), size)
    )
    walk = "".join(f"({segment}+d" for segment in segments) + last
    # At most ``size`` runs are left under the one on top.
    pops = 1 << low // 2
    clear = f"q{'i' * (2 * size // pops)}[d{'2p' * pops}]{_ZERO}"
    row = f"{walk}{')' * len(segments)}[d2(d2+p+dp-)]{_ZERO}"
    return _finish(fold, f"{row}d{clear}", 2)


def looped_lookup(truth_table: str) -> str | None:
    """Fold the inputs into ``h`` and ``r`` by one counted loop, then count down.

    :func:`segment_lookup` writes a Horner step out per input.  Here a count
    ``c`` pushed on top runs one step a round: ``[d3[d4ii4](p+dp-)2](p+dp-)``
    takes ``[c, h, a, b, ...]`` to ``[c - 1, h, 2a + b, ...]``, ``a`` the
    sum so far, and drops the count at 0.  ``h`` folds the same way, one swap
    shallower, where that is shorter than its steps written out.  Leading
    ignored inputs are popped; the kept inputs must be every input after them.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if len(kept) < 2 or kept != list(range(kept[0], n)):
        return None
    low = min(_LOW, len(kept) - 1)
    high = len(kept) - low
    written = f"[d2ii2]{_ZERO}" * (high - 1)
    looped = f"q{'i' * (high - 1)}[d2[d3ii3]{_ZERO}]{_ZERO}" if high > 1 else ""
    fold = "p" * kept[0] + min(written, looped, key=len)
    fold += f"q{'i' * (low - 1)}[d3[d4ii4]{_ZERO}2]{_ZERO}"
    return _count_down(fold, read_at(truth_table, kept, n), low)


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
    adds = "".join(_add(weights.get(i, 0)) for i in range(n))
    return _finish(f"q{adds}", _forks(steps), 1)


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
    # The state is all that is left, so ``p`` clears it as ``pq`` would.
    ending = _mapped([int(bool(answer)) for answer in found.answers])
    ending = ending[: ending.rindex("pq") + 1] + ending[ending.rindex("pq") + 2 :]
    return f"q{'i' * found.start}q{'i' * n}{loop}{ending}i"


def caballo_request(request: GenerationRequest) -> Program:
    """Emit the shortest of the two trees, the three lookups and the walk."""
    table = request.table
    if len(set(table)) == 1:
        return caballo(table)
    others = (
        segment_lookup(table),
        summed_lookup(table),
        walk(table),
        looped_lookup(table),
    )
    return min([_tree(table), *filter(None, others)], key=len)
