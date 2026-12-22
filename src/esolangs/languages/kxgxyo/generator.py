"""kxgxyo Boolean program generator: a decision tree races two other routes.

Each node of the tree reads its input byte (0 or 1) and tests it: ``a z <one>
r <zero>``.  A tree pushes no negative literal, so a value never returns
to zero and the one-branch is never left: every leaf prints its answer and then spins in
an empty loop on a nonzero top (``z r``), ending the run by an exact
repeat.  Hence no ``r`` closing a node is ever reached and the zero test
is never run on a zero that is read again, so a tree's answers do not depend
on whether ``z`` pops the zero it skips on (the page leaves it open).
A leaf pushes its own nonzero value (``k 48 g y z r``).  A node whose
halves are all-0 and all-1 answers its input: it reads and drops the
rest (``a o``), prints 48 plus its byte and spins on that
(``a a o k 48 x g y z r``).  A constant subtable
reads the inputs it ignores (output follows the last read) and is then a
leaf; a node whose halves agree reads its input untested.

The stored lookup (lookup.py) pushes the table first and lets the inputs dig
into it; it ships random tables from n=5.  The shared route (shared.py) keeps
the subtable id as a value: about 34 chars a merge, and ``2m - m'`` merges a
level of ``m`` subtables with ``m'`` children, so poly n on narrow tables.

Size:
    At most 3T/4 + O(sqrt T log T) chars, the lookup's; through n=4 the worst
    is 31, 54, 98 and 156.
    n=4 parity: 150 chars; n=10 random 1847: 1,652 chars;
    n=12 random 1847: 5,079 chars.

Decisions:
    The tree writes a repeated subtree once per place it is reached: a
    loop body runs where it is written.  The shared route instead keeps
    the subtable id as a value and pays a reservoir zero per merge.
    A symmetric table is not counted apart: its levels hold at most
    n + 1 subtables, which the shared route already merges.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.kxgxyo.lookup import lookup_kxgxyo
from esolangs.languages.kxgxyo.shared import shared_kxgxyo
from esolangs.runtime._program import Program


def kxgxyo(truth_table: str) -> str:
    """Build a kxgxyo program printing ``truth_table[row]`` for the inputs.

    The tree races the shared route and the stored lookup and wins ties.
    """
    routes = (_tree(truth_table), shared_kxgxyo(truth_table))
    lookup = lookup_kxgxyo(truth_table)
    return min((*routes, lookup) if lookup else routes, key=len)


def _tree(truth_table: str) -> str:
    """The decision tree, every node and leaf written where it is reached."""
    n = _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    out: list[str] = []

    def node(depth: int, k: int) -> None:
        sub = ids[depth][k]
        if sub < 2:
            # Output follows the last read, so a constant subtable reads the
            # inputs it ignores.
            out.extend("a" * (n - depth))
            out.append(f"k {48 + sub} g y z r")
            return
        zero, one = ids[depth + 1][2 * k], ids[depth + 1][2 * k + 1]
        out.append("a")
        if zero == one:
            node(depth + 1, 2 * k)
            return
        if (zero, one) == (0, 1):
            # The byte just read is the answer: read and drop the inputs it
            # ignores (``a o``, as long as one ``a`` in each of the two
            # branches it replaces), then print it.
            out.extend(["a o"] * (n - depth - 1))
            out.append("k 48 x g y z r")
            return
        out.append("z")
        node(depth + 1, 2 * k + 1)
        out.append("r")
        node(depth + 1, 2 * k)

    node(0, 0)
    return " ".join(out)


def kxgxyo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return kxgxyo(request.table)
