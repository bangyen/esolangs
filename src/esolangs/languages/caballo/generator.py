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

Size:
    33T/4 + n - 4 chars at most for n>=2 (parity); n=10 and: 38 chars, n=10 random
    1847: 5,541 chars.  Where shorter, a shared route (:mod:`.shared`)
    replaces the tree: n=6 parity 288 chars against 530, mod3_narrow n=16
    1,131 against 409,608. The maxima at n=9 and n=10 are 4,113 and 8,284 characters.

Decisions:
    The tree repeats equal subtrees: Caballo has no names or jumps.  The
    shared route instead keeps the subtable's index on the stack and sums
    a filter per subtable.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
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


def caballo_request(request: GenerationRequest) -> Program:
    """Emit the shorter of the tree and the shared route (:mod:`.shared`)."""
    tree = caballo(request.table)
    shared = shared_caballo(request.table)
    return shared if shared is not None and len(shared) < len(tree) else tree
