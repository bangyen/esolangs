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

Where shorter, :func:`lookup` stores the table's runs instead.

Size:
    33T/4 + n - 4 chars at most for 2<=n<=4 (parity), 11T/2+16n-11 from
    n=11 (the lookup; 222 at n=5, 5,398 at n=10); n=10 and: 38 chars,
    n=10 random 1847: 3,540 chars.
    Where shorter, a shared route (:mod:`.shared`)
    replaces the tree: n=6 parity 288 chars against 530, mod3_narrow n=16
    1,131 against 409,608.

Decisions:
    The tree repeats equal subtrees: Caballo has no names or jumps.  The
    shared route instead keeps the subtable's index on the stack and sums
    a filter per subtable.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.caballo.shared import shared_caballo
from esolangs.runtime._program import Program


def caballo(truth_table: str) -> str:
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
        return f"({_tree(flipped, n)}(1+i-)+{'p' * n}i)"
    return f"({_tree(truth_table, n)}(i+-)+{'p' * n})"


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


def lookup(truth_table: str) -> str:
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
    runs = [
        j for j in range(len(entries)) if entries[j] != (entries[j - 1] if j else "0")
    ]
    walk, at = "", 0
    for j in runs:
        pop = "p" if entries[j] == "1" else "p-"
        walk += "d" * (j - at) + (pop if j == runs[-1] else f"({pop}+")
        at = j
    walk += ")" * (len(runs) - 1)
    return f"({fold}{walk}(i+-)+{'p' * n})"


def caballo_request(request: GenerationRequest) -> Program:
    """Emit the shortest of the tree, the shared route and the lookup."""
    tree = caballo(request.table)
    if len(set(request.table)) > 1:
        tree = min(tree, lookup(request.table), key=len)
    shared = shared_caballo(request.table, len(tree))
    return shared if shared is not None and len(shared) < len(tree) else tree
