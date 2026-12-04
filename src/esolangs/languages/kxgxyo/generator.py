"""kxgxyo Boolean program generator: a decision tree no branch ever leaves.

Each node reads its input byte (0 or 1) and tests it: ``a z <one> r
<zero>``.  With no subtraction a value never returns to zero, so the
one-branch is never left: every leaf prints its answer and then spins in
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
    61T/4 - 7 chars at most for n>=2, reached by parity (31 at n=1, by
    ``10``); n=4 parity: 237 chars, n=10 random 1847: 11,203 chars.

Decisions:
    Repeated subtrees are not shared: kxgxyo has no names or jumps
    outside a loop, and a loop body runs where it is written.
    A symmetric table is not counted: with no subtraction and inputs
    read as bytes 0/1, a sum's only test is zero.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program


def kxgxyo(truth_table: str) -> str:
    """Build a kxgxyo program printing ``truth_table[row]`` for the inputs."""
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
