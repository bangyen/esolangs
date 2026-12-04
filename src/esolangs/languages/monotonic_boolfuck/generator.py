"""Monotonic Boolean generator: a decision tree walked by pointer divergence.

No bit is ever cleared, so a branch cannot flip a flag.  The tree is laid out
along the tape instead: every node and leaf is entered on a zero cell whose
left neighbour is 1, and leaves the pointer on a zero cell to the right of
everything written.  A node reads its input bit ``x`` onto its entry cell
``p`` (the other seven bits of the byte are consumed at the 1 in ``p+1``,
which it sets), then runs ``[>>`` one ``>]>[>`` zero ``>]``.  On ``x=1`` the
first loop runs the one-subtree from ``p+2``, its ``]`` retests a zero cell
and exits, and the second ``[`` meets a zero cell and skips the zero-subtree.
On ``x=0`` the first loop is skipped and ``>`` lands on the 1 at ``p+1``, so
only the zero-subtree runs.  A leaf prints ``'0'``/``'1'`` (bits ``v 0 0 0 1
1 0 0``) reading the 1 on its left.  A constant span is a leaf and an input
whose halves are equal is consumed untested; both read the 1 on the entry
cell's left, ``<`` then eight ``,`` a byte then ``>``.  A node whose halves are
the two different leaves prints bit 0 itself (``x`` or its negation, by one
loop pair) and the shared ``0 0 0 1 1 0 0`` once.

Size:
    Linear in T = 2^n: worst 53T/2 - 21 chars at n=2 (parity), 53T/2 - 28
    from n=3 (parity one row off in a 01 pair).  A symmetric table races
    one block per set count, (n+1)(2n+3) cells set right to left; n=4
    parity: 202 chars.
    Constants from n=2: 3n+19+2b chars, 14n+9+2b commands, b the answer.
"""

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: Read onto ``p``, then consume the byte's other seven bits on a set bit.
_READ = ">1<,>,,,,,,,<"
#: Leaves ``'0'`` and ``'1'`` differ only in bit 0: print ``x`` or its negation
#: there, then the common ``0 0 0 1 1 0 0`` on the cells right of the 1 at ``p+1``.
_PAIR = {0: ";>>;;;<;;>;;", 1: "[>>;]>[;>>];;;<<;;>>;;"}
_LEAF = {0: ";;;;<;;>;;", 1: "<;>;;;<;;>;;"}


def _consume(inputs: int) -> str:
    """Read ``inputs`` whole bytes on the set bit left of the entry cell."""
    return "<" + "," * (8 * inputs) + ">" if inputs else ""


def monotonic_boolfuck(truth_table: str) -> str:
    """Build a Monotonic Boolfuck program printing ``truth_table[row]``."""
    n = _validate_truth_table(truth_table)
    if (digit_value := constant_output(truth_table)) is not None:
        bit = int(digit_value)
        if n == 1:
            tail = ">" + _LEAF[0] if not bit else _LEAF[1][1:]
            return "1" + "," * 8 + tail
        # Ones absorb every byte; the loop advances to a fresh zero after n reads.
        return "1" + ">1" * (n - 1) + "<" * (n - 1) + "[,,,,,,,,>]" + _LEAF[bit]
    ids = subtree_ids(truth_table)

    def tree(depth: int, k: int, pending: int) -> str:
        """Code for subtable ``k`` at ``depth`` after ``pending`` untested inputs."""
        node = ids[depth][k]
        if node < 2:
            return _consume(pending + n - depth) + _LEAF[node]
        zero, one = 2 * k, 2 * k + 1
        if depth + 1 == n:  # two different leaves: print their shared byte once
            return _consume(pending) + _READ + _PAIR[ids[n][zero]]
        if ids[depth + 1][zero] == ids[depth + 1][one]:
            return tree(depth + 1, zero, pending + 1)
        return (
            f"{_consume(pending)}{_READ}[>>{tree(depth + 1, one, 0)}>]"
            f">[>{tree(depth + 1, zero, 0)}>]"
        )

    # Opposite adjacent moves touch no cell on the infinite zero tape.
    built = ("1>" + tree(0, 0, 0)).replace("><", "")
    if (outputs := counted_outputs(truth_table, n)) is None:
        return built
    return min(built, _counted(outputs), key=len)


#: From count k's offset 0: bit 0 is the output, then 0 0 0 1 1 0 0 from the
#: block's 0 at offset 1 and 1 at offset 2.
_PRINT_BLOCK = ";>;;;>;;<;;"


def _counted(outputs: str) -> str:
    """Lay out one block per set count; each set input moves one block right.

    Block k holds output k at offset 0, a 0 and a 1 at offsets 1 and 2, and
    per input i a read cell (0) at 3 + 2i and a set consume cell beside it.
    Input i reads in the current block; on a 1, ``[`` walks a block right
    to the next block's unread cell, where ``]`` falls through.  After n
    inputs the pointer is in block[set count], which prints its byte.
    """
    n = len(outputs) - 1
    width = 3 + 2 * n
    ones = set()
    for k, bit in enumerate(outputs):
        base = k * width
        ones.update({base + 2, *(base + 4 + 2 * i for i in range(n))})
        if bit == "1":
            ones.add(base)
    # Set the cells right to left, ending on block 0's first read cell.
    code = [
        "1" * (cell in ones) + "<" * (cell > 0) for cell in range(max(ones), -1, -1)
    ]
    code.append(">>>")
    code += [",>,,,,,,,<[" + ">" * width + "]>>"] * (n - 1)
    code.append(",>,,,,,,,<[" + ">" * width + "]")
    code.append("<" * (3 + 2 * (n - 1)) + _PRINT_BLOCK)
    return "".join(code)


def monotonic_boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return monotonic_boolfuck(request.table)
