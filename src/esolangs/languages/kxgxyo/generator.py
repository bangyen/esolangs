"""kxgxyo Boolean program generator: a decision tree no branch ever leaves.

Each node reads its input byte (0 or 1) and tests it: ``a z <one> r
<zero>``.  A tree pushes no negative literal, so a value never returns
to zero and the one-branch is never left: every leaf prints its answer and then spins in
an empty loop on a nonzero top (``z r``), ending the run by an exact
repeat.  Hence no ``r`` closing a node is ever reached and the zero test
is never run on a zero that is read again, so the answers do not depend
on whether ``z`` pops the zero it skips on (the page leaves it open).
A leaf pushes its own nonzero value (``k 48 g y z r``).  A last-level
node whose halves are ``01`` answers its input: it prints 48 plus the
byte read and spins on that (``a k 48 x g y z r``).  A constant subtable
reads the inputs it ignores (output follows the last read) and is then a
leaf; a node whose halves agree reads its input untested.

Size:
    61T/4 - 7 chars at most for n>=2, reached by parity through n=4 (31
    at n=1, by ``10``); n=4 parity: 237 chars.  The shared route
    (shared.py) is taken where shorter: about 34 chars a merge, and
    ``2m - m'`` merges a level of ``m`` subtables with ``m'`` children,
    so poly n on narrow tables (mod3_narrow n=16: 1,455 chars against the
    tree's 895,656), from n=5 on parity, and from about n=8 on random
    tables (n=10 random 1847: 7,667 chars against the tree's 11,203).

Decisions:
    The tree writes a repeated subtree once per place it is reached: a
    loop body runs where it is written.  The shared route instead keeps
    the subtable id as a value and pays a reservoir zero per merge.
    A symmetric table is not counted apart: its levels hold at most
    n + 1 subtables, which the shared route already merges.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.kxgxyo.shared import shared_kxgxyo
from esolangs.runtime._program import Program


def kxgxyo(truth_table: str) -> str:
    """Build a kxgxyo program printing ``truth_table[row]`` for the inputs.

    The tree races the shared route and wins ties.
    """
    tree = _tree(truth_table)
    shared = shared_kxgxyo(truth_table)
    return shared if len(shared) < len(tree) else tree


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
        if depth == n - 1 and (zero, one) == (0, 1):
            # The byte just read is the answer.  Higher up, reading the
            # ignored inputs would bury it under their bytes.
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
