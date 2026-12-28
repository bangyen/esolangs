"""Boolfuck Boolean program generator: a stored lookup the inputs walk.

One cell an entry, a zero region behind the entries, and each input that is 1
moves the head right by its weight; as far back as the entries reach lies the
answer.  Bytes stream little-endian, so an input's first bit is its value and
the other seven land on a spent cell.  The first ``d`` essential inputs branch
instead of walking (``_depth``), and each branch writes only its half.
Inputs the table cannot tell apart share a weight, so a symmetric table stores
its answers by count ([ablations.class_weights]); a negative weight walks on a
0.  Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`).  From five inputs a binary counter of the inputs can swim
through the table to the row's entry in fewer chars, and from eight it
usually does (:func:`_swim`).

Size:
    At most 2T + 21*2^b + 2^(m+1) + 10m - 9 chars (b = max(0, (n-3)//2),
    m = n - b), O(T); n=10 parity: 140 chars, n=10 random 1847: 1,685 chars,
    n=16 random 1847: 98,381 chars.
    n=12 majority: 172 chars, against 6,603 by row.

Decisions:
    Racing the swim's stored complement makes no guard program over 5%
    longer (4.6% at random n=8 worst on the guard set), so it stays out.
    Retired under the 12 benchmark tables' bar: a flag tree, two tables in
    turn, an affine stream and shared AND/XOR gates.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import WeightedLookup, input_weights, signed_sums
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.boolfuck.walk import walk
from esolangs.runtime._program import Program

#: Reads an ignored input byte into a zero cell, leaving it zero.
_SKIP = ",,,,,,,,"

#: Print the current cell as an ASCII digit, its low bit first.
_PRINT = ";[+];;;+;;+;;"

#: Race the swim (:func:`_swim`) after the other routes.
_SWIM = True

#: The swim reads its inputs in one loop that counts them on preset flags.
_READER = True

#: The swim clears each crossed table cell in place for its next run flag.
_CLEAR = True


def _depth(m: int) -> int:
    """Branch levels for ``m`` essential inputs: ``(m - 3) // 2``, at least 0.

    It balances about 20 chars a branch against the halved walk and return: on
    40 random tables an arity the shortest depth from m=5 to 16.
    """
    return max(0, (m - 3) // 2)


def _stored(entries: str) -> str:
    """Write ``entries`` rightward, ending one cell past the zero after them."""
    return "".join("+>" if entry == "1" else ">" for entry in entries) + ">"


def _branch(entries: str, weights: Sequence[int], left: int) -> str:
    """Store the block that the next ``left`` essential inputs select.

    Input cell ``P`` and else flag ``P-1``, which padding bit 5 sets: the one
    side clears ``P`` with bits 6 and 7 and stores from it, a zero to its left
    and the flag left of every block, so the else test there is skipped; the
    else side clears the flag with them and steps back onto ``P``.
    """
    if not left:
        return _stored(entries)
    if not weights[0]:
        return _SKIP + _branch(entries, weights[1:], left)
    half = len(entries) // 2
    one = _branch(entries[half:], weights[1:], left - 1)
    zero = _branch(entries[:half], weights[1:], left - 1)
    return f",<,,,,,>[,,{one}]<[,,>{zero}<]>"


def _walked(weights: Sequence[int], size: int) -> str:
    """Move right by each set input's weight, then back ``size`` and print.

    A set input's cell is left 1 behind the head, which never reads it again.
    """
    reads = "".join(
        "," + "+" * (weight < 0) + "[" + ">" * abs(weight) + "],,,,,,,"
        if weight
        else _SKIP
        for weight in weights
    )
    return reads + "<" * (size + 1) + _PRINT


def _indexed(truth_table: str, n: int) -> list[str]:
    """Return the lookups by row and by sum."""
    weights, table = input_weights(truth_table, n)
    essential = [i for i in range(n) if weights[i]]
    depth = _depth(len(essential))
    first = essential[depth - 1] + 1 if depth else 0
    lookup = _branch(table, weights, depth) + _walked(
        weights[first:], len(table) >> depth
    )
    summed = (
        _stored(answers) + _walked(shared, len(answers))
        for shared, _, answers in signed_sums(WeightedLookup(weights, table))
    )
    # An opening move only relabels cells on a uniform two-way tape.
    return [program.lstrip(">") for program in (lookup, *summed)]


def _rev(value: int, n: int) -> int:
    """Return ``value``'s ``n`` bits in reverse order."""
    return int(f"{value:0{n}b}"[::-1], 2)


def _swim(table: str, n: int) -> str:
    """Read the inputs into a binary counter that swims through the table.

    The table is stored
    rightward from its last entry, then a dummy cell ``D`` after entry 0, a
    run flag ``F`` and the counter's bits MSB first.  The writer leaves 1s on
    ``F`` and all counter cells but the last; one leftward loop reads each
    input's first bit one cell right of the flag it stands on and its other
    seven onto that flag, the last a 0 (``_READER``), so it stops on ``D``
    after exactly n inputs, with no EOF read and no walk back.  Input k lands
    on the counter's k-th cell from the LSB, so the counter holds the row with
    its bits reversed and the table is stored in that order.  One loop sets
    the table cell left of ``F`` to 1 as the next flag (``_CLEAR``), shifts
    the counter one cell left onto the old flag and counts it down; the
    underflow borrow clears the flag, so after counter+1 passes the cell left
    of it holds the row's entry.  Off, the inputs are read rightward and a
    ten-cell carry takes each table cell across the counter into a hole.  The
    head never goes left of its start cell, so the opening moves stay.  Each
    row runs about n*2^n commands: T log T.
    """
    bits = table
    if _READER:
        bits = "".join(table[_rev(value, n)] for value in range(len(table)))
    entries = "".join("+>" if entry == "1" else ">" for entry in reversed(bits))
    if _READER:
        reads = ">" + "+>" * (n - 1) + "+[>,<,,,,,,,<]>+"
    else:
        reads = ">+>" + ",>,,,,,,," * n + "<" * (n + 1)
    if _CLEAR:
        cross = "<[+]+>+"
        shift = ">" + ">".join(["[+<+>]"] * n)
    else:
        cross = "<[+" + ">" * (n + 2) + "+" + "<" * (n + 2) + "]"
        shift = ">" + ">".join(["[+<+>]"] * (n + 1))
    count = "<+[<+]>[>]"
    loop = "[" + cross + shift + count + "<" * (n + 1) + "]"
    return entries + reads + loop + "<" + _PRINT


def boolfuck(truth_table: str) -> str:
    """Return a native Boolfuck program for an MSB-first truth table."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Eight reads clear each unary counter cell: ASCII digits end with bit zero.
        reads = "+>" * n + "<" * n + "[,,,,,,,,>]" if n >= 3 else "," * (8 * n)
        flip = "+" if bit == "1" else ""
        return reads + flip + ";" + flip + ";;;+;;+;;"
    programs = _indexed(truth_table, n)
    if (walked := walk(truth_table, n)) is not None:
        programs.append(walked)
    if _SWIM:
        programs.append(_swim(truth_table, n))
    return min(programs, key=len)


def boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return boolfuck(request.table)
