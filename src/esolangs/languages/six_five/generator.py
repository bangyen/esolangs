"""6-5 Boolean program generator: a decision tree of ``7V`` tests.

:func:`six_five` emits AND and NAND with one shared zero exit; other tables
use a decision tree that folds constant subtrees,
jumps to its repeated subtrees where that is shorter and shares duplicates
past the label budget (35).  From six inputs the tree races a walk storing
two rows a cell, whose first inputs run to a block's mark
(:func:`_six_five_packed`).  Where its labels overflow, past 29 inputs, a
plain walk (:func:`_six_five_walk`) takes over, and past 35 one with
conditional strides (:func:`_six_five_guarded`), so it is total.
Every route ends at an explicit halt.  A table symmetric in its essential
inputs races a pointer that counts their ones (:func:`_six_five_counted`).
Where the leading inputs leave only two tables, a walk finds which and a
second takes that bit for its first input (:func:`_six_five_split`).
A table a few states answer also races one loop over the inputs
(:mod:`.walk`; two adjacent ones at n=12: 233 -> 85 chars, majority
133 -> 107).  Another stores the inputs first, to take two numbers' bits in step
(``a < b`` at n=12: 817 -> 161 chars).

Size:
    O(T) worst case, small for structured tables; n=10 parity: 79 chars,
    n=10 and: 70 chars (NAND 70), n=10 random 1847: 1,139 chars.
    About 7T/8 chars at most from six inputs.
    Constants: n + 11/12 chars and commands.

Decisions:
    The positional walk spends ``n`` labels plus its home loop's.
    Counting tree labels exactly rather than as a bound made one n == 6 table longer
    (:func:`_six_five_markers`).  Dropping the old DAG precheck shrinks
    sharing-heavy tables (:func:`_six_five_hoisted`).
"""

import string
from collections.abc import Callable, Sequence
from typing import NamedTuple

from esolangs.generation.helpers import (
    _ASCII_ZERO,
    _validate_truth_table,
    permute_truth_table,
    stored_inputs,
    subtree_ids,
    subtree_slot,
)
from esolangs.generation.projection import (
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.six_five.walk import paired, walked
from esolangs.runtime._program import Program

__all__ = ["six_five"]

# ``0..9A..Z`` names 0..35 per the spec; the interpreter's fallthrough
# past ``Z`` is undefined behaviour (``docs/limitations.md``), not a feature.
_SIX_FIVE_MAX_LABEL = 10 + len(string.ascii_uppercase) - 1


#: A walk read's -40, 48/49 to the 8/9 its ``79`` names, in the fewest
#: tokens: seven (``9`` is -6, ``2`` is -5), not eight ``2``s.
_SIX_FIVE_NORMALIZE = "9999922"

#: A tree read's 0 bit (1 is one more): under ``7n``'s cap of 35 by -17,
#: three tokens as is each leaf's +16..+18, where 8/9 took seven.
_SIX_FIVE_HELD = 31
_SIX_FIVE_TREE_NORMALIZE = "992"

#: Walk home: left until the cell reads the sentinel 5 (table cells are 0/1).
#: The loop's ``4`` is the program's first, so label 1.
_SIX_FIVE_RETURN = "43758" + "1"

#: The node test: skip the left arm's jump when the bit is 0.
_SIX_FIVE_TEST = "7V"


def _six_five_label(value: int) -> str:
    """Return the single character 6-5 reads as ``value`` for a 7n/8n operand."""
    if not 0 <= value <= _SIX_FIVE_MAX_LABEL:
        raise ValueError(f"6-5 has no operand character for {value}")
    return str(value) if value < 10 else chr(value + ord("A") - 10)


def _six_five_markers(ids: Sequence[Sequence[int]]) -> int:
    """Count label-bearing nodes before sharing or ignored-input skips.

    Constant IDs fold. Count both identical nonconstant halves: this gate
    is a bound; exact skip counts grew one n=6 program from 341 to 561.
    """

    def count(level: int, block: int) -> int:
        if ids[level][block] < 2:
            return 0
        return 1 + count(level + 1, 2 * block) + count(level + 1, 2 * block + 1)

    return count(0, 0)


def six_five(truth_table: str) -> str:
    """Build a 6-5 program for ``truth_table`` (length ``2**n``, MSB first).

    Node and leaf shapes: ``_NodeEmitter.emit``, :func:`_six_five_leaf`.
    """
    return _drop_final_halt(_six_five(truth_table))


def _drop_final_halt(program: str) -> str:
    """Drop a closing ``0`` instruction: running off the end also halts."""
    i = last = 0
    while i < len(program):
        last = i
        i += 2 if program[i] in "78" else 1  # ``7n`` and ``8n`` take an operand
    return program[:-1] if program[last:] == "0" else program


def _six_five(truth_table: str) -> str:
    plain = _six_five_plain(truth_table)
    n = _validate_truth_table(truth_table)
    summed = signed_sums(WeightedLookup(*input_weights(truth_table, n)))
    counted = map(_six_five_counted, summed)
    looped = []
    if len(set(truth_table)) > 1:
        labels = "".join(map(_six_five_label, range(_SIX_FIVE_MAX_LABEL + 1)))
        walk = walked(truth_table, n, _SIX_FIVE_MAX_LABEL, labels)
        looped = [walk] if walk else []
        looped += paired(truth_table, n, _SIX_FIVE_MAX_LABEL, labels)
    split = _six_five_split(truth_table, n)
    return min([plain, *counted, *split, *looped], key=len)


def _six_five_split(truth_table: str, n: int) -> list[str]:
    """Return the walks that look two halves up in turn.

    The first :func:`_six_five_walk` ends on its answer.  Each value of it
    walks home to the 5 and steps to the second walk's start, one the bit's
    weight further on (:func:`~esolangs.generation.projection.split_lookups`).
    Both tables stand right of both walks' starts, the first nearer home.
    Positions count two-cell strides; both walks start past the 5.
    """
    programs = []
    # Strides only go right.
    for split in split_lookups(
        input_weights(truth_table, n),
        lambda lookup: len(lookup.table),
        signed=False,
    ):
        first, state = split.first, split.state
        m = max(i for i, weight in enumerate(first.weights) if weight) + 1
        weights = (first.weights[:m], split.second.weights[m:])
        labels = 5 + sum(bool(weight) for half in weights for weight in half)
        if labels > _SIX_FIVE_MAX_LABEL:
            continue
        base = max(1 + m + len(first.table), 1 + n - m)
        out = "5" + "1" * (1 + m) + "1".join(_six_five_marks(first.table))
        out += "1" * (base - m - len(first.table))
        out += "1".join(_six_five_marks(split.second.table))
        out += _SIX_FIVE_RETURN + "1"
        steps, label = _six_five_steps(weights[0], 1)
        # A one runs on, and a zero jumps to the second way home.
        zero = label + 2
        out += steps + "718" + _six_five_label(zero)
        start = "1" * (base - (n - m))
        out += "43758" + _six_five_label(label + 1) + start + "1" * state
        out += "8" + _six_five_label(label + 4)
        out += "4" + "43758" + _six_five_label(label + 3) + start + "4"
        steps, _ = _six_five_steps(weights[1], label + 4)
        programs.append(out + steps + _six_five_const(48) + "A0")
    return programs


def _six_five_marks(table: str) -> list[str]:
    """Return each row's write into a blank cell."""
    return ["62" if bit == "1" else "" for bit in table]


def _six_five_steps(weights: Sequence[int], label: int) -> tuple[str, int]:
    """Return reads striding the inputs' weights and one more a read.

    The labels used so far go in, and those used after come out.
    """
    out = ""
    for weight in weights:
        if not weight:
            out += "B1"
            continue
        label += 1
        out += "B" + _SIX_FIVE_NORMALIZE + "79" + "8" + _six_five_label(label)
        out += "1" * weight + "4" + "1"
    return out, label


def _six_five_counted(counted: SignedSum) -> str:
    """Return the program whose pointer counts the essential inputs' ones.

    The answers by count stand in every other cell left of the origin, the
    count of all ones nearest it; a read in the cells between steps right
    on a 1, and the last step lands one cell right, on the count's answer.
    A class of interchangeable inputs steps its weight: past the first, each
    test finds a blank cell, never a held 0, and steps again.
    At n=12 majority is 3,431 -> 125 chars and two classes of six 3,862 -> 339.
    """
    weights, _, counts = counted
    # Ones as 1 over blank zeros, or every answer as 5 or 6: the shorter.
    marks, lift = min(
        (["62" if bit == "1" else "" for bit in counts], 48),
        (["6" if bit == "1" else "5" for bit in counts], 43),
        key=lambda pair: sum(map(len, pair[0])),
    )
    paint = "3" + "33".join(reversed(marks)) + "3"
    reads = "".join(
        "B" + _SIX_FIVE_TREE_NORMALIZE + ("7V1" if weight > 0 else "7W1") * abs(weight)
        if weight
        else "B"
        for weight in weights
    )
    return paint + reads + "13" + _six_five_const(lift) + "A0"


def _six_five_plain(truth_table: str) -> str:
    n = _validate_truth_table(truth_table)
    ones = truth_table.count("1")
    if ones in (0, len(truth_table)):
        return (
            "B" * n
            + "1"
            + ("66666666" if truth_table[0] == "0" else "666655555")
            + "A0"
        )
    if truth_table.count(truth_table[-1]) == 1:
        return _six_five_and(n, negate=truth_table[-1] == "0")
    used = essential_inputs(truth_table, n)
    # On its essential inputs alone; one essential input with the last
    # ignored ties at n=2 (22 chars) and takes more steps.
    projected = read_at(truth_table, used, n)
    if (used[-1] == n - 1 or len(used) > 1) and projected.count(projected[-1]) == 1:
        return _six_five_and(n, negate=projected[-1] == "0", used=used)
    # Identity and reverse: random n=7 10.8% (200 tables), parity/and/or 12-14%;
    # n >= 8 random exceeds the label budget either way, so 0%.
    best = _six_five_chosen(truth_table, _six_five_orders(truth_table))
    if n > 5:
        packed = _six_five_packed(truth_table)
        if packed and (not best or len(packed) < len(best)):
            return packed
    # The plain walk spends a label per input rather than per subtree.
    return best or _six_five_walk(truth_table)


def _six_five_and(
    n: int, *, negate: bool = False, used: list[int] | None = None
) -> str:
    """Read all inputs, then test backward through one shared zero leaf.

    A leaf prints the held bit, 31 or 32, plus 17; ``negate`` prints the
    31 plus 18 and the 32 plus 16 (NAND n=8 118 -> 97 chars).

    [ablations.fallthrough_one_arm]: AND alone clears the fixed-window bar.
    The fresh one arm falls through under ``7W``; two labels suffice at
    every arity. No table-dependent search or generic layout flag is needed.

    An ignored input is a bare ``B`` into the cell the next read overwrites;
    those after the last essential one go to a blank cell two right, ``1B..33``
    (n=8, last ignored: 106 -> 89 chars).
    """
    used = list(range(n)) if used is None else used
    m = len(used)
    # Jump operand 2, then the shared zero marker; n=1 needs only label 1.
    root = "24" if m > 1 else "1"
    zero, one = ("666A0", "655A0") if negate else ("665A0", "665A0")
    reads = "".join("B13" if i in used else "B" for i in range(used[-1]))
    late = n - 1 - used[-1]
    drop = "1" + "B" * late + "33" if late else ""
    head = reads + "B992" + drop + "7V8" + root + zero
    return head + "4" + "39927W81" * (m - 1) + one


def _six_five_orders(truth_table: str) -> dict[tuple[int, ...], None]:
    """Return the two raced orders: identity and reverse."""
    n = _validate_truth_table(truth_table)
    identity = tuple(range(n))
    return dict.fromkeys((identity, tuple(reversed(identity))))


def _six_five_chosen(truth_table: str, orders: dict[tuple[int, ...], None]) -> str:
    """Return the shortest shared tree over ``orders``, or ``""`` if none fits.

    Each order's tree may jump to its repeated subtrees.
    """
    candidates = (
        _six_five_hoisted(
            truth_table
            if perm == tuple(range(len(perm)))
            else permute_truth_table(truth_table, perm),
            perm,
        )
        for perm in orders
    )
    # An empty candidate overflowed the label budget: it must not win on length 0.
    return min(filter(None, candidates), key=len, default="")


def _six_five_walk(truth_table: str) -> str:
    """Emit the positional-walk 6-5 program: the whole table on the tape.

    Spends ``n`` labels plus the home loop's: the branching moves the
    pointer, not the cursor.  Row ``j`` is preloaded at stride ``n + j``
    (cell ``2 * (n + j)``; ``1`` moves two cells), ones as ``62``; a loop
    then walks left to the sentinel 5 at cell 0, not a ``3`` per cell.
    Each bit is read where the
    pointer stands: bit 1 skips the ``8n`` into ``2**(n-1-i)`` strides, bit 0
    jumps past them; both share one more stride, so after ``n`` bits the
    pointer is at the indexed row and the leaf adds 48 and prints.  The
    shared stride keeps every ``B`` behind the final cell.  Dense n == 10:
    11 labels, 3253 chars.

    An ignored input is ``B1``, its shared stride alone, and the table is
    laid out at the rest.  It has no ``4``, so labels count essential inputs:
    ``8n`` names the n-th ``4``, and a skipped one misroutes every later jump.
    """
    n = _validate_truth_table(truth_table)
    if n > _SIX_FIVE_MAX_LABEL:
        return _six_five_guarded(truth_table)
    weights, projected = input_weights(truth_table, n)
    out, label = _six_five_preload(projected, n), 0
    back = 2 * (n + len(projected) - 1)
    if (
        back > len(_SIX_FIVE_RETURN) + 1
        and sum(map(bool, weights)) < _SIX_FIVE_MAX_LABEL
    ):
        # A sentinel at cell 0 and a leftward loop replace the 3s home.
        out = "5" + out.removesuffix("3" * back) + _SIX_FIVE_RETURN
        label = 1
    steps, _ = _six_five_steps(weights, label)
    return out + steps + _six_five_const(48) + "A0"


#: The packed walk's four stored values, most frequent pair first, and
#: their one-token spellings.
_PACKED_VALUES = (0, 6, -5, -6)
_PACKED_TEXT = {0: "", 6: "6", -5: "2", -6: "9"}
#: The decoder adds 6 (``6``: values 6, 12, 1, 0 under ``7n``'s 0..35),
#: then 10 (``55``) when the select bit is 1: eight distinct keys.
_PACKED_SHIFT, _PACKED_SELECT = 6, 10


#: The cell that ends the walk home, and the marks that head the later blocks:
#: none is a stored pair, and the commonest is one token.
_SIX_FIVE_HOME = 10
_SIX_FIVE_MARKS = (5, 11, 12, 1, *range(15, 19), *range(20, 36))


#: Labels besides the walk's: the home loop's and the decoder's six.
_PACKED_LABELS = 7


def _six_five_loops(inputs: int) -> int:
    """Return how many of the walk's ``inputs`` seek a mark, at the fewest tokens.

    Seeking costs nine more than a step of no strides and a second label;
    ``2^h - 1`` blocks gain a mark.
    """
    best = 1 << inputs, 0
    for h in range(1, min(inputs, _SIX_FIVE_MAX_LABEL - _PACKED_LABELS - inputs) + 1):
        marks = sum(
            1 + len(_six_five_const(_SIX_FIVE_MARKS[level])) << h - 1 - level
            for level in range(h)
        )
        best = min(best, (marks + 9 * h + (1 << inputs - h), h))
    return best[1]


def _six_five_packed(truth_table: str) -> str:
    """Emit a positional walk storing two rows a cell, or ``""`` past the labels.

    The last essential input selects within the cell: cell ``j`` holds
    rows ``2j`` and ``2j + 1`` as one of four one-token values, so the
    stored part and the strides both halve
    ([ablations.packed_pairs_20261217]).  Inputs are read in the odd cells
    between.  Marks head the blocks in ruler order, so the first inputs move
    a block's width by running right to the next mark of their level
    ([ablations.mark_loops]); the others step.  Then the select bit is read
    left of the landing cell, and the decoder jumps to the answer by the cell
    value plus ten for a 1, testing whichever of the two answers has fewer
    keys.
    """
    n = _validate_truth_table(truth_table)
    weights, projected = input_weights(truth_table, n)
    select = max(i for i, weight in enumerate(weights) if weight)
    pairs = [int(projected[j : j + 2], 2) for j in range(0, len(projected), 2)]
    ranked = sorted(range(4), key=lambda pair: -pairs.count(pair))
    value = {pair: _PACKED_VALUES[rank] for rank, pair in enumerate(ranked)}
    stored = ["1" + _PACKED_TEXT[value[pair]] for pair in pairs]
    walked = [weight // 2 for weight in weights[:select]]
    inputs = sum(map(bool, walked))
    if inputs + _PACKED_LABELS > _SIX_FIVE_MAX_LABEL:
        return ""
    loops = _six_five_loops(inputs)
    block = len(pairs) >> loops
    for j in range(1, 1 << loops):
        level = (j & -j).bit_length() - 1
        stored[j * block] = (
            "1" + _six_five_const(_SIX_FIVE_MARKS[level]) + stored[j * block]
        )
    back, label = 2 * (len(pairs) + (1 << loops) - 1), 0
    out = "".join(stored)
    if loops or back > len(_SIX_FIVE_RETURN) + 1:
        home = _six_five_label(_SIX_FIVE_HOME)
        out, label = f"55{out}437{home}81", 1
    else:
        out += "3" * back
    out += "3"
    for weight in walked:
        out += "B"
        if not weight:
            continue
        # 48 and 49 become 31 and 32.
        out += _SIX_FIVE_TREE_NORMALIZE + "7W8"
        if weight >= block:
            mark = _SIX_FIVE_MARKS[(weight // block).bit_length() - 1]
            out += _six_five_label(label + 2) + "341"
            out += "7" + _six_five_label(mark) + "8" + _six_five_label(label + 1) + "34"
            label += 2
        else:
            label += 1
            out += _six_five_label(label) + "1" * weight + "4"
    out += "113"
    keys: tuple[list[int], list[int]] = ([], [])
    for pair in set(pairs):
        for bit in (0, 1):
            answer = pair >> (1 - bit) & 1
            keys[answer].append(value[pair] + _PACKED_SHIFT + _PACKED_SELECT * bit)
    hit = int(len(keys[1]) <= len(keys[0]))
    tests = sorted(keys[hit])
    label += 1
    first, hit_label = label + 1, label + len(tests)
    out += "6" + "3B" + _SIX_FIVE_NORMALIZE + "79" + "8"
    # Inputs after the select bit are read into its spent cell.
    out += _six_five_label(label) + "13" + "55" + "3" + "4" + "B" * (n - 1 - select)
    out += "13"
    for offset, key in enumerate(tests[:-1]):
        out += "7" + _six_five_label(key) + "8" + _six_five_label(first + offset)
        out += "8" + _six_five_label(hit_label) + "4"
    out += "7" + _six_five_label(tests[-1]) + "8" + _six_five_label(hit_label + 1)
    for answer in (hit, 1 - hit):
        out += "4" + "13" + _six_five_const(48 + answer) + "A0"
    return out


def _six_five_preload(truth_table: str, n: int) -> str:
    """Store 1 for ones, then return to the entry cell."""
    out = ["1" * n]
    for row, bit in enumerate(truth_table):
        if bit == "1":
            out.append("62")
        if row != len(truth_table) - 1:
            out.append("1")
    out.append("3" * (2 * (n + len(truth_table) - 1)))
    return "".join(out)


def _six_five_guarded(truth_table: str) -> str:
    """Emit an O(T) positional walk with one label and no loops.

    Answers occupy odd cells; reads occupy the preceding even cells.
    Each bit normalizes to 31/32. Repeat ``7V 1`` for its weight: zero
    stays on its 31 and skips every move; one moves onto untouched zero
    cells, so every later test allows its move. A jump over the first
    bit's plain strides saves T-5 characters. The geometric weights give
    at most 13*T/2 + 4*n + 12 executed commands.
    """
    n = _validate_truth_table(truth_table)
    out = ["13" + _six_five_preload(truth_table, 0) + "3"]
    out.append("B" + _SIX_FIVE_TREE_NORMALIZE + "7W81")
    out.append("1" * (1 << (n - 1)) + "4")
    for bit in range(1, n):
        out.append("B" + _SIX_FIVE_TREE_NORMALIZE)
        out.append("7V1" * (1 << (n - 1 - bit)))
    out.append("13" + "6" * 8 + "A0")
    return "".join(out)


def _six_five_reads(
    n: int, stored: set[int], lazy: set[int]
) -> tuple[str, dict[int, int], int, int]:
    """Return the reads, each stored input's cell, the end pointer and next slot.

    Reads run in input order; only a stored input claims a cell, so the kept
    bits occupy a contiguous block from cell 0 and every clobbered read
    reuses the one cell past it.
    """
    cell_of: dict[int, int] = {}
    reads = ""
    slot = 0
    pos = 0
    for i in range(n):
        reads += _six_five_move(pos, slot)
        pos = slot
        reads += "B"
        if i in stored:
            reads += "" if i in lazy else _SIX_FIVE_TREE_NORMALIZE
            cell_of[i] = slot
            slot += 1
    return reads, cell_of, pos, slot


def _six_five_hoisted(
    truth_table: str,
    perm: tuple[int, ...],
) -> str:
    """Emit the read-up-front 6-5 program for one input order.

    ``truth_table`` is already permuted; ``perm`` names the stream input a
    node tests.  Returns ``""`` when this order overflows the 35 labels.
    Only inputs the tree branches on get a cell (others read into a shared
    scratch), so the kept bits are a contiguous block from cell 0.  A stored
    read is normalized by -17 where it lands, or at its one node (``7n`` is
    capped at 35, so 48/49 cannot be tested).  A leaf prints from the cell
    it stands on (32 on the jump, 31 on the fall-through); the pointer's entry
    position is a function of level alone.
    """
    n = _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    # The tree is preferred while it fits: it is what every committed size
    # measurement was taken against, and sharing only pays once there are
    # duplicates worth merging.  Past the budget the DAG is tried before
    # the order is given up on.
    shared = _six_five_markers(ids) > _SIX_FIVE_MAX_LABEL
    stored = stored_inputs(truth_table, perm)
    # An input the tree tests at one node alone is normalized there, not at
    # its read: the same three tokens, run only on the paths through it.
    uses = _six_five_use_counts(ids, perm, stored)
    lazy = set() if shared else {i for i, used in uses.items() if used == 1}
    reads, cell_of, pos, slot = _six_five_reads(n, stored, lazy)
    # A clobbered read leaves 48/49 under the pointer, so the cell the reads
    # finish on is blank only when the last read was stored and advanced past
    # it.  A whole-table constant has no parent cell to print from and builds
    # its digit from zero, so it needs a cell no read ever wrote: step one
    # past the shared scratch when the final read clobbered.
    scratch = slot + 1 if n and (n - 1) not in stored else slot
    tree = _Tree(truth_table, perm, cell_of, ids, lazy, scratch)

    def emit(layout: _Layout) -> str:
        return _NodeEmitter(layout, tree).emit(0, 0, 2 ** len(perm), pos, None)

    # One layout handles sharing both inside and beyond the plain-tree budget.
    # The old DAG precheck rejected layouts the emitter can fit: 50 seeded
    # dense n=7 tables shrink from 37,828 to 17,803 characters without it.
    plain = _Layout.shared(emit) if shared else emit(_Layout())
    if not plain:
        return ""
    jumped = _Layout.shared(emit) if not shared else ""
    return reads + (jumped if jumped and len(jumped) < len(plain) else plain)


class _Layout:
    """Lay out a 6-5 tree's branches, jumping to a repeated subtree's copy.

    ``8n`` names the n-th ``4`` in the program, not a scope, so a branch
    may name a subtree emitted for another parent.  A right subtree already
    has a ``4``; a left one falls through, so a left copy that is jumped to
    later gets a ``4`` of its own.  Which ones are is known only after the
    layout, so :meth:`shared` lays the tree out twice: a first pass records
    the copies jumped to, the second marks exactly those.  Plain
    (``share`` false) it is the unshared tree.
    """

    def __init__(
        self,
        *,
        share: bool = False,
        probe: bool = False,
        targets: frozenset[tuple[int, ...]] = frozenset(),
    ) -> None:
        self.share = share
        self.probe = probe
        self.targets = targets
        self.marker = 0
        self.placed: dict[tuple[int, ...], int] = {}
        self.jumped: set[tuple[int, ...]] = set()

    @classmethod
    def shared(cls, tree: Callable[["_Layout"], str]) -> str:
        """Lay ``tree`` out shared; ``""`` if it overflows the labels."""
        probe = cls(share=True, probe=True)
        tree(probe)
        final = cls(share=True, targets=frozenset(probe.jumped))
        text = tree(final)
        return text if final.marker <= _SIX_FIVE_MAX_LABEL else ""

    def agrees(self, ids: Sequence[Sequence[int]], level: int, lo: int) -> bool:
        """Whether a shared layout passes over this test: its halves agree."""
        if not self.share:
            return False
        block = lo >> (len(ids) - 1 - level)
        return ids[level + 1][2 * block] == ids[level + 1][2 * block + 1]

    def name(
        self,
        ids: Sequence[Sequence[int]],
        level: int,
        lo: int,
        entry: int,
        *,
        skip: bool,
        leaf: tuple[int, ...],
    ) -> tuple[int, ...] | None:
        """Name the subtree at rows ``lo..`` of ``level`` by what fixes its code.

        A node's code is fixed by its rows and ``entry``, a leaf's by its bit
        and ``leaf`` (the value it builds on, say).  ``skip`` follows the
        tests :meth:`agrees` passes over, when passing over one emits nothing.
        """
        if not self.share:
            return None
        block = lo >> (len(ids) - 1 - level)
        _level, _block, key = subtree_slot(ids, level, block, skip=skip)
        return (*key, *leaf) if key[0] < 0 else (*key, entry)

    def _label(self, value: int) -> str:
        # Shared layouts discard text above the budget; plain trees must fit.
        if value > _SIX_FIVE_MAX_LABEL and not self.share:
            raise AssertionError("plain tree exceeds label budget")
        return _six_five_label(min(value, _SIX_FIVE_MAX_LABEL))

    def branch(
        self,
        zero: tuple[int, ...] | None,
        build_zero: Callable[[], str],
        one: tuple[int, ...] | None,
        build_one: Callable[[], str],
    ) -> str:
        """Return a node's test, its jump right, and both arms.

        A label is the index of its ``4`` among every ``4`` in the emitted
        string, so the right arm's is allocated *after* the left arm, whose
        markers all precede it.  An arm already emitted is a jump.
        """
        if zero in self.placed:
            self.jumped.add(zero)
            left = "8" + self._label(self.placed[zero])
        else:
            left = ""
            if zero is not None and (self.probe or zero in self.targets):
                self.marker += 1
                self.placed[zero] = self.marker
                left = "" if self.probe else "4"
            left += build_zero()
        if one in self.placed:
            self.jumped.add(one)
            return _SIX_FIVE_TEST + "8" + self._label(self.placed[one]) + left
        self.marker += 1
        label = self.marker
        if one is not None:
            self.placed[one] = label
        right = "4" + build_one()
        return _SIX_FIVE_TEST + "8" + self._label(label) + left + right


def _six_five_node_kind(
    ids: Sequence[Sequence[int]],
    perm: tuple[int, ...],
    cells: set[int] | dict[int, int],
    level: int,
    lo: int,
    hi: int,
) -> tuple[str, int]:
    """Classify the span at ``level`` over rows ``[lo, hi)``; return (kind, mid).

    ``leaf``: deep enough, or constant, so the span folds.  ``skip``: the
    level's input is not in ``cells``, so only the zero half is descended.
    ``branch``: a real test over both halves.  The emitter and the use
    counter share this one classification instead of each re-walking the
    same leaf/skip/branch decisions by hand; ``cells`` is the stored-input
    set for counting, the cell map for emitting.
    """
    mid = (lo + hi) // 2
    if level == len(perm) or ids[level][lo // (hi - lo)] < 2:
        return "leaf", mid
    if perm[level] not in cells:
        return "skip", mid
    return "branch", mid


def _six_five_use_counts(
    ids: Sequence[Sequence[int]], perm: tuple[int, ...], stored: set[int]
) -> dict[int, int]:
    """Count the tree paths that test each stored input, to find the lazy ones.

    Mirrors the walk ``_NodeEmitter.emit`` will descend, via the shared
    :func:`_six_five_node_kind`.  A stored input tested on exactly one path
    is normalized at that node rather than at its read.
    """
    uses = dict.fromkeys(stored, 0)

    def tally(level: int, lo: int, hi: int) -> None:
        kind, mid = _six_five_node_kind(ids, perm, stored, level, lo, hi)
        if kind == "leaf":
            return
        if kind == "skip":
            tally(level + 1, lo, mid)
            return
        uses[perm[level]] += 1
        tally(level + 1, lo, mid)
        tally(level + 1, mid, hi)

    tally(0, 0, 2 ** len(perm))
    return uses


def _six_five_leaf(value: str, entry: int, held: int | None, scratch: int) -> str:
    """Emit the leaf printing ``value`` from the cell it is entered on.

    ``held`` is the value the entry cell is known to hold (``None`` when no
    node tested anything); the leaf adds the difference to it.  A held-less
    leaf builds its digit from zero on ``scratch``.
    """
    if held is None:
        # No node tested anything, so no cell holds a known value.
        digit = _ASCII_ZERO + int(value)
        return _six_five_move(entry, scratch) + _six_five_const(digit) + "A0"
    return _six_five_const(_ASCII_ZERO + int(value) - held) + "A0"


class _Tree(NamedTuple):
    """What every node of one order's hoisted tree reads."""

    truth_table: str
    perm: tuple[int, ...]
    cell_of: dict[int, int]
    ids: Sequence[Sequence[int]]
    lazy: set[int]
    scratch: int


class _NodeEmitter:
    """Emit the nodes of one hoisted tree over one layout.

    Holds the two things every node needs -- the layout being laid out
    over and the tree being read -- so a node call carries only the span
    and the pointer state that actually change from node to node.
    """

    def __init__(self, layout: _Layout, tree: _Tree) -> None:
        self.layout = layout
        self.tree = tree

    def emit(self, level: int, lo: int, hi: int, entry: int, held: int | None) -> str:
        """Emit one node (or folded leaf) of the hoisted tree.

        A node is ``7V``: ``7`` compares the cell to 31, a zero bit skips
        the ``8n`` jump into the left subtree, a one bit jumps to the
        n-th ``4``.  ``entry`` is the cell the pointer stands on; ``held``
        the value known to be there.  A leaf prints from the cell it
        stands on (32 on the jump, 31 on the fall-through); the pointer's
        entry position is a function of level alone.
        """
        tree = self.tree
        kind, mid = _six_five_node_kind(
            tree.ids,
            tree.perm,
            tree.cell_of,
            level,
            lo,
            hi,
        )
        if kind == "leaf":
            return _six_five_leaf(tree.truth_table[lo], entry, held, tree.scratch)
        # A clobbered input has no cell to test.  Its bit cannot change the
        # answer, so the two halves of this span are value-identical and
        # descending into either is the same function -- take the zero half,
        # which keeps the row span halving in step with the level.  Shared,
        # any test whose halves agree is passed over the same way.
        if kind == "skip" or self.layout.agrees(tree.ids, level, lo):
            return self.emit(level + 1, lo, mid, entry, held)
        cell = tree.cell_of[tree.perm[level]]
        return self._test_node(level, lo, mid, hi, cell, _six_five_move(entry, cell))

    def _test_node(
        self, level: int, lo: int, mid: int, hi: int, cell: int, nav: str
    ) -> str:
        """Emit a real ``7V`` branch node, both arms sharing by name."""
        tree = self.tree
        if tree.perm[level] in tree.lazy:
            nav += _SIX_FIVE_TREE_NORMALIZE

        def zero() -> str:
            return self.emit(level + 1, lo, mid, cell, _SIX_FIVE_HELD)

        def one() -> str:
            return self.emit(level + 1, mid, hi, cell, _SIX_FIVE_HELD + 1)

        # No inverted-bit print: from 31/32 it is 17 characters to a node's 14.
        # A child's code is fixed by its rows and the cell it is entered from,
        # the parent's, so that pair names it for sharing.
        layout = self.layout
        return nav + layout.branch(
            layout.name(tree.ids, level + 1, lo, cell, skip=True, leaf=(0,)),
            zero,
            layout.name(tree.ids, level + 1, mid, cell, skip=True, leaf=(1,)),
            one,
        )


def _six_five_move(frm: int, to: int) -> str:
    """Pointer ops walking from cell ``frm`` to cell ``to``.

    ``1`` steps two right, ``3`` one left (a no-op at cell 0), so rightward
    by ``d`` is ``ceil(d / 2)`` ones plus a ``3`` when ``d`` is odd.
    """
    if to > frm:
        distance = to - frm
        return "1" * ((distance + 1) // 2) + ("3" if distance % 2 else "")
    return "3" * (frm - to)


def _six_five_const(value: int) -> str:
    """Instructions adding nonnegative ``value`` to the current cell, fewest first.

    ``k = ceil(value / 6)`` tokens of ``6``/``5`` reach all of ``[5k, 6k]``,
    every leaf's 16..18 and 48..49 included; ``62`` pairs made +40 cost 14
    to +41's 7, so 0-leaves paid double.  Below 20, ``6``s then ``62`` pairs.
    """
    k = -(-value // 6)
    if 5 * k <= value:
        return "6" * (value - 5 * k) + "5" * (6 * k - value)
    q, r = divmod(value, 6)
    # A remainder of five already satisfies 5*k <= value.
    return "6" * q + "62" * r


def six_five_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return six_five(request.table)
