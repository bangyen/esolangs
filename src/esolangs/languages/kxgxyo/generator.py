"""kxgxyo Boolean program generator: a decision tree races three other routes.

An input character's code is 48 plus its bit.  The tree pushes one -48 for
each test on its deepest path, so a node reads, adds and tests its bit:
``a x z <one> r <zero>``.  The bit stays on top, and a node below drops it
first (``o``).  Every leaf prints its answer and then spins in an empty loop
on a nonzero top (``z r``), ending the run by an exact repeat, so no ``r``
closing a node is ever reached.  A leaf pushes its own nonzero value
(``k 48 g y z r``).  A node whose halves are all-0 and all-1 answers its
input: it reads and drops the rest (``a o``), prints the character it read
and spins on that (``a a o g y z r``).  A constant subtable reads the inputs
it ignores (output follows the last read) and is then a leaf; a node whose
halves agree reads its input untested.

The stored lookup (lookup.py) pushes the table first and lets the inputs dig
into it; it ships random tables from n=5, and runs twice where the leading
inputs leave only two tables: n=12 random xor halves 1,714 chars against
2,559.  The shared route (shared.py) keeps the subtable id as a value: about
34 chars a merge, and ``2m - m'`` merges a level of ``m`` subtables with
``m'`` children, so poly n on narrow tables.
A walk (walk.py) runs a table's state machine, one loop round an input.

Size:
    At most 3T/4 + O(sqrt T log T) chars, the lookup's; through n=4 the worst
    is 39, 66, 119 and 181.
    n=4 parity: 131 chars; n=10 random 1847: 1,702 chars;
    n=12 random 1847: 5,138 chars.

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
from esolangs.languages.kxgxyo.walk import walked
from esolangs.runtime._program import Program


def kxgxyo(truth_table: str) -> str:
    """Build a kxgxyo program printing ``truth_table[row]`` for the inputs.

    The tree races the shared route, the stored lookup and a walk and wins ties.
    """
    routes = [_tree(truth_table), shared_kxgxyo(truth_table)]
    others = (
        lookup_kxgxyo(truth_table),
        walked(truth_table, _validate_truth_table(truth_table)),
    )
    return min([*routes, *filter(None, others)], key=len)


def _tree(truth_table: str) -> str:
    """The decision tree, every node and leaf written where it is reached."""
    n = _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    out: list[str] = []
    deepest = 0

    def node(depth: int, k: int, tests: int, *, litter: bool) -> None:
        """Write a subtree; ``litter`` is a value left above the next -48."""
        nonlocal deepest
        sub = ids[depth][k]
        if sub < 2:
            # Output follows the last read, so a constant subtable reads the
            # inputs it ignores.
            out.extend("a" * (n - depth))
            out.append(f"k {48 + sub} g y z r")
            return
        zero, one = ids[depth + 1][2 * k], ids[depth + 1][2 * k + 1]
        if zero == one:
            out.append("a o")
            node(depth + 1, 2 * k, tests, litter=litter)
            return
        if (zero, one) == (0, 1):
            # The character just read is the answer: read and drop the inputs
            # it ignores, then print it.
            out.append("a")
            out.extend(["a o"] * (n - depth - 1))
            out.append("g y z r")
            return
        deepest = max(deepest, tests + 1)
        if litter:
            out.append("o")
        out.append("a x z")
        node(depth + 1, 2 * k + 1, tests + 1, litter=True)
        out.append("r")
        node(depth + 1, 2 * k, tests + 1, litter=True)

    node(0, 0, 0, litter=False)
    offsets = ["k -48", *["g"] * (deepest - 1)] if deepest else []
    return " ".join([*offsets, *out])


def kxgxyo_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return kxgxyo(request.table)
