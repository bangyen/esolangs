"""kxgxyo Boolean program generator: a decision tree no branch ever leaves.

Each node reads its input byte (0 or 1) and tests it: ``a z <one> r
<zero>``.  With no subtraction a value never returns to zero, so the
one-branch is never left: every leaf prints its answer and then spins in
an empty loop on a nonzero top (``z r``), ending the run by an exact
repeat.  Hence no ``r`` closing a node is ever reached and the zero test
is never run on a zero that is read again, so the answers do not depend
on whether ``z`` pops the zero it skips on (the page leaves it open).
A leaf on a one-branch spins on the input byte 1 still on top (``k 49 y
z r``); any other leaf pushes its own nonzero value (``k 48 g y z r``).
A constant subtable reads the inputs it ignores (output follows the last
read) and is then a leaf; a node whose halves agree reads its input
untested.

Size:
    18T - 7 chars at most for n>=1, reached by every full tree; n=4 parity:
    281 chars, n=10 random 1847: 12,651 chars.

Decisions:
    Repeated subtrees are not shared: kxgxyo has no names or jumps
    outside a loop, and a loop body runs where it is written.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def kxgxyo(truth_table: str) -> str:
    """Build a kxgxyo program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    out: list[str] = []

    def node(depth: int, k: int, *, on_one: bool) -> None:
        sub = ids[depth][k]
        if sub < 2:
            # Output follows the last read, so a constant subtable reads the
            # inputs it ignores; a read covers the one-branch's byte 1.
            out.extend("a" * (n - depth))
            digit = 48 + sub
            spin_on_input = on_one and depth == n
            out.append(f"k {digit} y z r" if spin_on_input else f"k {digit} g y z r")
            return
        zero, one = ids[depth + 1][2 * k], ids[depth + 1][2 * k + 1]
        out.append("a")
        if zero == one:
            node(depth + 1, 2 * k, on_one=False)
            return
        out.append("z")
        node(depth + 1, 2 * k + 1, on_one=True)
        out.append("r")
        node(depth + 1, 2 * k, on_one=False)

    node(0, 0, on_one=False)
    return " ".join(out)


def kxgxyo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return kxgxyo(request.table)
