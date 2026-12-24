"""Caballo Boolean program generator: the wiki's conditional, as a signed sum.

The inputs are the stack, the first on top. ``dp`` keeps a positive top
and pops it; ``(p+dp-)`` subtracts those stacks from the popped input,
keeping just the zero rows. Signed weights make the subtraction exact.
A tree of these selectors leaves one empty stack of weight 1 per true
row and none per false row. A zero subtable costs nothing; a one-child
node omits its sum. The empty stack is turned into
the answer once, after the tree: ``(i+-)`` maps ``[]`` to ``[1]`` plus ``-[]``,
and a sibling branch of n pops adds the ``[]`` of weight 1, so a 1 row ends as
``[1]`` and a 0 row as ``[]``.  A table with more ones than zeros builds the
complement's tree and ends ``(1+i-)`` beside n pops and an ``i``
([ablations.signed_sum]).
A constant subtable pops what is left (``p`` per level); a node whose halves
agree pops its input untested.

Where shorter, :func:`lookup` stores the table's runs instead, or
:func:`paired_lookup` the runs of two rows a step, or
:func:`summed_lookup` the runs by a sum of the inputs at weights of either
sign: ``a < b`` on six bits each 3,075 -> 332 chars.  Where the leading inputs
leave two tables, one program leaves which in a cell of its own above the later
inputs, and a second program runs on that stack.
A rest that splits again takes another.

A table few states answer may be walked, one loop round an input
(:mod:`.walk`, [ablations.state_machine]), or one of each half up to n=12:
``a < b`` on six bits each 332 -> 114 chars.

Size:
    31, 59 and 105 chars at most at n=2..4, 27T/8+16n-14 from n=5 (the
    paired lookup), about 64T/19+16n-13 from n=8 (the lesser lookup);
    n=10 and: 38 chars, n=10 random 1847:
    2,774 chars, n=10 parity walked: 64 chars.
    Where shorter, a shared route (:mod:`.shared`)
    wins on few distinct subtables no short sum decides: a four-state
    automaton at n=8, 576 chars against 761.

Decisions:
    The tree repeats equal subtrees: Caballo has no names or jumps.  The
    shared route instead keeps the subtable's index on the stack and sums
    a filter per subtable.  Keeping two inputs under the row prices at 2.3
    chars a row against 2.5, before its longer ending.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sum,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.caballo.shared import shared_caballo
from esolangs.languages.caballo.walk import stepped, walked
from esolangs.runtime._program import Program


def _finish(selected: str, n: int, *, held: bool, own: bool = False) -> str:
    """Turn ``[]`` weighing the row's answer into ``[1]`` or ``[]``.

    ``held``: the stack goes on below, so the answer takes a pushed cell,
    unless ``selected`` leaves a zero of its ``own``.
    """
    cell = "q" * held
    return f"({selected}{'' if own else cell}(i+-)+{'p' * n}{cell})"


def caballo(truth_table: str, *, held: bool = False) -> str:
    """Build a Caballo program printing ``[1]`` or ``[]`` for each row.

    A table with more ones than zeros builds the complement's tree
    ([ablations.signed_sum]).
    """
    n = _validate_truth_table(truth_table)
    if "1" not in truth_table:
        return "p" * n
    if "0" not in truth_table:
        return "p" * n + "i"
    if 2 * truth_table.count("1") > len(truth_table):
        flipped = "".join("10"[c == "1"] for c in truth_table)
        cell = "q" * held
        return f"({_tree(flipped, n)}{cell}(1+i-)+{'p' * n}{cell}i)"
    return _finish(_tree(truth_table, n), n, held=held)


def _tree(truth_table: str, n: int) -> str:
    """Selectors leaving an empty stack of weight 1 on each 1 row."""
    ids = subtree_ids(truth_table)
    out: list[str] = []

    def node(depth: int, k: int) -> None:
        if ids[depth][k] < 2:
            # Reached only as a live constant 1: a 0 child is never entered.
            out.append("p" * (n - depth))
            return
        zero, one = ids[depth + 1][2 * k], ids[depth + 1][2 * k + 1]
        if zero == one:
            out.append("p")
            node(depth + 1, 2 * k)
        elif zero == 0:
            out.append("dp")
            node(depth + 1, 2 * k + 1)
        elif one == 0:
            out.append("(p+dp-)")
            node(depth + 1, 2 * k)
        else:
            out.append("(dp")
            node(depth + 1, 2 * k + 1)
            out.append("+(p+dp-)")
            node(depth + 1, 2 * k)
            out.append(")")

    node(0, 0)
    return "".join(out)


#: ``[a, b, ...] -> [2a + b, ...]``: the wiki's Addition, adding twice.
_HORNER = "[d2ii2](1+di-)p"


def lookup(truth_table: str, *, held: bool = False) -> str:
    """Fold the essential inputs into the row r, then walk the table's runs.

    Each input after the first essential one adds by :data:`_HORNER`; an
    ignored one is popped (``p`` before the first, ``2p`` after).  At each
    run boundary j, r - j forks: ``p`` leaves ``[]`` with weight +1 where a
    run of ones starts and ``p-`` with -1 where one ends, and the other arm
    ``d``-steps to the next boundary, dropping every r below it.  So ``[]``
    carries weight f(r), turned into the answer as the tree's is.  The
    entries cost one ``d`` each, a boundary four or five more.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    fold = "".join(
        ("" if i == kept[0] else _HORNER)
        if i in kept
        else ("p" if i < kept[0] else "2p")
        for i in range(n)
    )
    return _finish(fold + _walk(entries), n, held=held)


def _walk(entries: str) -> str:
    """Return the forks leaving ``[]`` weighing ``entries[r]`` from ``[r]``."""
    runs = [
        j for j in range(len(entries)) if entries[j] != (entries[j - 1] if j else "0")
    ]
    walk, at = "", 0
    for j in runs:
        pop = "p" if entries[j] == "1" else "p-"
        walk += "d" * (j - at) + (pop if j == runs[-1] else f"({pop}+")
        at = j
    return walk + ")" * (len(runs) - 1)


def _add(k: int) -> str:
    """``[a, x, ...] -> [a + kx, ...]`` for a bit x; a negative k lifts a by -k."""
    if k > 0:
        return f"2(p+dp({'i' * k}+-))"
    return f"{'i' * -k}2(p+dp({'d' * -k}+-))"


def _fold(weights: list[int]) -> dict[int, str]:
    """The shortest sum of ``weights`` by its sign: 1 from the least, -1 from the most.

    The top counts units of some weight.  An input is added in units by
    :func:`_add`; or, where its weight divides the unit and has the sign,
    ``[d2`` + m ``i`` + ``2](1+di-)p`` is ``[a, x] -> [ma + x]`` and its
    weight is the unit from there.  The same over a pushed zero only makes
    the unit smaller.  The first input is the top as it stands, or is added
    to a pushed zero.
    """
    kept = [i for i, weight in enumerate(weights) if weight]
    first = weights[kept[0]]
    best = {(abs(first), 1 if first > 0 else -1): ""}
    units = {1, *map(abs, weights)} - {0}
    for unit in units:
        if first % unit == 0:
            for sign in (1, -1):
                best.setdefault((unit, sign), "q" + _add(sign * first // unit))
    for weight in weights[kept[0] + 1 :]:
        if not weight:
            best = {state: fold + "2p" for state, fold in best.items()}
            continue
        after: dict[tuple[int, int], str] = {}
        for (unit, sign), fold in best.items():
            steps = []
            for new in units:
                if unit % new or weight % new:
                    continue
                count = sign * weight // new
                loop = f"[d2{'i' * (unit // new)}2](1+di-)p"
                steps.append(
                    (new, _add(count) if new == unit else f"q2{loop}{_add(count)}")
                )
                if count == 1:
                    steps.append((new, loop))
            for new, step in steps:
                held = after.get((new, sign))
                if held is None or len(fold + step) < len(held):
                    after[new, sign] = fold + step
        best = after
    return {
        sign: "p" * kept[0] + fold for (unit, sign), fold in best.items() if unit == 1
    }


def summed_lookup(truth_table: str, *, held: bool = False) -> str | None:
    """Walk the runs of the answers by a sum of the inputs, or None without one.

    The sums are :func:`signed_sum`'s and :func:`counted_lookup`'s, each
    from its least up or from its most down.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if len(kept) < 2:
        return None
    table = read_at(truth_table, kept, n)
    sums = []
    if signed := signed_sum(table, len(kept)):
        sums.append((signed.weights, signed.outputs))
    if counted := counted_lookup(input_weights(table, len(kept))):
        sums.append((counted.weights, counted.table))
    programs = []
    for weights, outputs in sums:
        placed = dict(zip(kept, weights, strict=True))
        folds = _fold([placed.get(i, 0) for i in range(n)])
        for sign, fold in folds.items():
            programs.append(_finish(fold + _walk(outputs[::sign]), n, held=held))
    return min(programs, key=len, default=None)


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


def paired_lookup(truth_table: str, *, held: bool = False) -> str:
    """Walk :func:`lookup`'s runs two rows a step, the last input left under r.

    A step's branch comes from :data:`_PAIR`.  ``(1+d-)(1+di-)`` then sums
    the counts on ``[]``.  The table needs two essential inputs.  ``held``
    pushes the zero that ``pp`` finds at the bottom of the stack.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    fold = []
    for i in range(n):
        if i < kept[0]:
            fold.append("p")
        elif i not in kept:
            fold.append("2p" if i < kept[-1] else "3p2")
        elif i not in {kept[0], kept[-1]}:
            fold.append(_HORNER)
    pairs = [(0, 0), *zip(*[map(int, entries)] * 2, strict=True)]
    bottom = "ppq" if held else "pp"
    steps = [
        (
            j,
            _PAIR[new[0] - old[0], new[1] - old[1]].replace("pp", bottom),
        )
        for j, (old, new) in enumerate(pairwise(pairs))
        if old != new
    ]
    walk = []
    at = 0
    for j, branch in steps[:-1]:
        walk.append(f"{'d' * (j - at)}({branch}+")
        at = j
    j, branch = steps[-1]
    walk.append("d" * (j - at) + branch)
    walk.append(")" * (len(steps) - 1))
    selected = f"{''.join(fold)}{''.join(walk)}(1+d-)(1+di-)"
    return _finish(selected, n, held=held, own=True)


def caballo_request(request: GenerationRequest) -> Program:
    """Emit the shortest program, several one after the other, or a walk."""
    n = _validate_truth_table(request.table)
    best = _shortest(request.table)
    for tables in split_chains(request.table, n):
        best = min(best, _split(tables), key=len)
    walks = walked(request.table, n), stepped(request.table, n)
    return min([best, *filter(None, walks)], key=len)


def _split(tables: Sequence[str]) -> str:
    """Put each table's answer above the later inputs, for the next to read."""
    *leads, last = tables
    return "".join(_shortest(bits, held=True) for bits in leads) + _shortest(last)


def _shortest(table: str, *, held: bool = False) -> str:
    """The shortest of the tree, the shared route and the lookups.

    ``held`` leaves the answer above the stack's other inputs, 0 written too.
    """
    best = caballo(table, held=held)
    if len(set(table)) > 1:
        best = min(best, lookup(table, held=held), key=len)
        if summed := summed_lookup(table, held=held):
            best = min(best, summed, key=len)
        if len(essential_inputs(table, _validate_truth_table(table))) > 1:
            best = min(best, paired_lookup(table, held=held), key=len)
    shared = shared_caballo(table, len(best))
    return shared if shared is not None and len(shared) < len(best) else best
