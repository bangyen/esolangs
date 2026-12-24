"""Boolfuck Boolean program generator: a decision tree over flip-only bit cells.

Tree cells ``2i`` / ``2i+1`` hold essential bit ``x_i`` and its level flag;
cell ``2m`` is the result R for m essential inputs, cell ``-1`` scratch.
Bytes stream little-endian, so the first bit read is the value bit; it lands
on the byte's cell and the other seven go to
scratch (bytes consumed whole).  Node ``i`` sets ``flag_i``; ``[+`` on the bit
clears it and runs the one-side (which clears the flag); ``[+`` on the flag runs
the zero-side only if the flag survived.  Every flag is 0 again on return.
An ignored input is read into scratch and the tree and the gates run over
the essential ones.  Constant subtrees fold to a leaf; a ``"1"`` leaf
flips R, and one leaf executes,
so R flips at most once.  From n=4,
two-input cofactors normalize to shared AND/XOR gates; input flips and output
bias distinguish their functions without extra flags.  Affine tables stream
through two data cells, toggling the accumulator once per selected bit.
A dense table is stored once instead (``lookup_stream``): the top
``(k-3)//2`` essential inputs branch in code, each branch writing only its
block of the table one cell per entry, and the rest walk ``2^place``
cells per set input over a zero region one block past the entries.  Inputs
the table cannot tell apart may walk one shared weight instead, over an entry
a count a class ([ablations.class_weights]).  A negative weight walks on a 0.
Where the leading inputs leave only two tables, a first walk finds which, and
a branch stores that one for the later inputs to walk.
A rest that splits again takes another.
Where few states read the inputs one at a time, a loop walks them
(:mod:`.walk`): n=12 two adjacent ones 3,377 -> 180 chars,
or over inputs held first, two numbers' halves in step.
Tree R prints as bit 0 of the answer byte; bits 1..3
print from a cleared flag cell, 4..5 after flipping it, 6..7 cleared
again: ``'0'``/``'1'`` in exactly 8 prints.

Size:
    Affine tables are O(n), other tables at most 3T/2 + 23*2^b +
    2^(m+1) + 11m - 9 chars (b = max(0, (n-3)//2), m = n - b, the lookup);
    n=10 parity: 140 chars, n=10 random 1847: 2,037 chars, n=16 random
    1847: 101,731 chars.
    n=12 majority: 184 chars, against the tree's 23,917.

Decisions:
    Deferring repeated residuals to unused level flags was retired: it paid
    only on guarded affine tables ([ablations.shared_blocks]).
    The gates are admitted up to the tree's own 2n^2 + 27n + 8 commands;
    admitting them up to the execution clause, 4n^2 + 30n + 8, was retired
    ([ablations.command_bound]).
    A unary count track deciding symmetric tables by one-count was retired: it
    won none of 1,410 against the class weights ([ablations.popcount_stream]).
"""

from collections.abc import Sequence
from typing import Literal

from esolangs.generation.algebraic import affine_form
from esolangs.generation.helpers import _validate_truth_table, move_text, subtree_ids
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    SplitLookup,
    WeightedLookup,
    chained_lookups,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.generation.shared_block import ContinuationCost as _Cost
from esolangs.generation.shared_flag import flag_tree_body
from esolangs.languages.boolfuck.walk import walk
from esolangs.runtime._program import Program

type _Kind = Literal["and", "xor"]
type _Normal = tuple[_Kind | None, int, bool, bool, int | None]


def affine_stream(table: str) -> str | None:
    """Stream an affine truth table through one input and one accumulator."""
    n = _validate_truth_table(table)
    if n < 2:
        return None
    form = affine_form(table, n)
    if form is None:
        return None
    bias, coefficients = form.bias, form.coefficients
    # Selected bytes cost at most 17 commands, ignored ones 10, plus at
    # most 19 for bias/printing: 17*n+19 fits the existing bound for n>=2.
    # Cells -1/0/1 use at most four address bits; machine/cursor state
    # needs bl(L)+12+bl(n), below the existing workspace formula for n>=2.
    parts = [">+<" if bias else ""]
    parts.extend(
        "," + ("[+>+<]" if coefficient else "") + "<,,,,,,,>"
        for coefficient in coefficients
    )
    # Ignored reads can leave cell 0 set; clear it before the ASCII high bits.
    parts.append("[+]>;<;;;+;;+;;")
    return "".join(parts)


def _normal(word: str) -> _Normal:
    if word.count("1") in (0, 4):
        return None, int(word[0]), False, False, None
    if word[0] == word[3] and word[1] == word[2]:
        return "xor", int(word[0]), False, False, None
    if word.count("1") in (1, 3):
        bias = int(word.count("1") == 3)
        exceptional = next(i for i, bit in enumerate(word) if int(bit) != bias)
        return "and", bias, not exceptional & 2, not exceptional & 1, None
    return "and", int(word[0]), False, False, 1 if word[0] == word[1] else 0


class _Emitter:
    """Boolfuck text plus head position and command count."""

    def __init__(self, result: int, carrier: int) -> None:
        self.out: list[str] = []
        self.pos = 0
        self.count = 0
        self.result = result
        self.carrier = carrier

    def emit(self, code: str) -> None:
        self.out.append(code)
        self.count += len(code)

    def move(self, target: int) -> None:
        self.emit(move_text(self.pos, target, ">", "<"))
        self.pos = target

    def clear(self, cell: int) -> None:
        self.move(cell)
        self.emit("[+]")

    def read_inputs(self, weights: Sequence[int]) -> None:
        """Read one byte per weight, an ignored one entirely into scratch.

        An essential input's value bit goes to the next cell pair.
        """
        cell = 0
        for weight in weights:
            if weight:
                self.move(2 * cell)
                self.emit(",")
                cell += 1
                self.move(_SCRATCH)
                self.emit("," * 7)
            else:
                self.move(_SCRATCH)
                self.emit("," * 8)

    def printer(self) -> None:
        self.move(self.result)
        self.emit(";")
        self.move(self.carrier)
        self.emit(";;;+;;+;;")


class _GateTree:
    """Prefix decision tree over the first ``n-2`` inputs, gates at the leaves."""

    def __init__(self, table: str, flags: dict[_Kind, int], emitter: _Emitter) -> None:
        self.table = table
        self.flags = flags
        self.e = emitter
        self.n = n = _validate_truth_table(table)
        self.depth = n - 2
        self.x = 2 * self.depth
        self.y = self.x + 2
        self.ids = subtree_ids(table)

    # Workspace: docs/proofs/boolfuck-gates.md.  After the prefix only x, y,
    # R and one pending flag can be 1, within the tree's tape bits from n=4.
    def leaf(self, value: int) -> None:
        e = self.e
        e.clear(self.x)
        e.clear(self.y)
        if value:
            e.move(e.result)
            e.emit("+")
        e.printer()

    def gate_leaf(self, lo: int, hi: int) -> _Cost[int]:
        e = self.e
        start = e.count
        kind, bias, flipx, flipy, forced = _normal(self.table[lo:hi])
        if kind is None:
            raise ValueError("constant cofactor reached a pending gate")
        if forced is not None:
            e.clear((self.x, self.y)[forced])
            e.emit("+")
        for cell, flip in ((self.x, flipx), (self.y, flipy)):
            if flip:
                e.move(cell)
                e.emit("+")
        if bias:
            e.move(e.result)
            e.emit("+")
        e.move(self.flags[kind])
        e.emit("+")
        return _Cost(e.count - start + int(forced is not None), target=self.flags[kind])

    def fork(self, i: int, lo: int, mid: int, hi: int, start: int) -> _Cost[int]:
        e = self.e
        bit, flag = 2 * i, 2 * i + 1
        e.move(flag)
        e.emit("+")
        e.move(bit)
        zero_entry = e.count - start + 1
        e.emit("[+")
        e.move(flag)
        e.emit("+")
        one_entry = e.count - start
        one = self.node(i + 1, mid, hi)
        finish = e.count
        e.move(bit)
        e.emit("]")
        one_finish = e.count - finish + 1  # the closing bracket rechecks [
        zero_start = e.count
        e.move(flag)
        e.emit("[+")
        one_finish += e.count - zero_start - 1  # the zero arm skips its +
        zero_entry += e.count - zero_start
        zero = self.node(i + 1, lo, mid)
        finish = e.count
        e.move(flag)
        e.emit("]")
        zero_finish = e.count - finish + 1
        return _Cost(
            0,
            (
                _Cost(one_entry + one_finish, (one,)),
                _Cost(zero_entry + zero_finish, (zero,)),
            ),
        )

    def node(self, i: int, lo: int, hi: int) -> _Cost[int]:
        e = self.e
        start = e.count
        if self.ids[i][lo // (hi - lo)] < 2:
            self.leaf(int(self.table[lo]))
            # Each clear executes at most four commands, one more than text.
            return _Cost(e.count - start + 2)
        if i == self.depth:
            return self.gate_leaf(lo, hi)
        n = self.n
        mid = (lo + hi) // 2
        left = self.ids[i + 1][lo >> (n - i - 1)]
        right = self.ids[i + 1][mid >> (n - i - 1)]
        if left == right:
            e.clear(2 * i)
            prefix = e.count - start + 1
            return _Cost(prefix, (self.node(i + 1, lo, mid),))
        return self.fork(i, lo, mid, hi, start)


def _gate_tail(tree: _GateTree, kind: _Kind) -> tuple[int, int]:
    """Emit one pending-gate tail; return (head distance, active commands)."""
    e, x, y, result = tree.e, tree.x, tree.y, tree.e.result
    pending = tree.flags[kind]
    distance = abs(pending - e.pos)
    e.move(pending)
    e.emit("[+")
    start = e.count
    if kind == "and":
        e.move(x)
        e.emit("[+")
        e.move(y)
        e.emit("[+")
        e.move(result)
        e.emit("+")
        e.move(y)
        e.emit("]")
        e.move(x)
        e.emit("]")
        e.clear(y)
    else:
        for cell in (x, y):
            e.move(cell)
            e.emit("[+")
            e.move(result)
            e.emit("+")
            e.move(cell)
            e.emit("]")
    e.printer()
    e.move(pending)
    active = e.count - start + (2 if kind == "xor" else 0) + 4
    e.emit("]")
    return distance, active


_SCRATCH = -1


def _command_bound(n: int) -> int:
    """Return the most commands a Boolfuck candidate over ``n`` inputs may take.

    The tree's own bound; the count build alone reaches the ledger's wider clause.
    """
    return 2 * n * n + 27 * n + 8


def normal_gates(table: str) -> str | None:
    """Return shared normalized gates where both existing ledgers admit them."""
    real = _validate_truth_table(table)
    weights, table = input_weights(table, real)
    n = len(table).bit_length() - 1
    # Prefix forks cost at most 15 commands per input. The AND/XOR tails
    # give 2*n*n + 25*n + 26, within the admission bound from n=9; each
    # table's count is still checked.  Native extreme paths attain it at n=9
    # (413) and n=16 (938).  Workspace holds from n=4
    # (docs/proofs/boolfuck-gates.md), so the race starts there: the gates
    # clear the bar from n=8, 9.9% at n=7 ([ablations.normal_gates]), and
    # never lose below.
    if n < 4:
        return None
    x = 2 * (n - 2)
    kinds = {_normal(table[row : row + 4])[0] for row in range(0, len(table), 4)} - {
        None
    }
    gates = [kind for kind in ("and", "xor") if kind in kinds]
    flags = {kind: x + 1 + 2 * i for i, kind in enumerate(gates)}
    e = _Emitter(result=2 * n, carrier=x + 1)
    e.read_inputs(weights)
    header_cost = e.count
    tree = _GateTree(table, flags, e)
    prefix = tree.node(0, 0, len(table))
    tails: dict[int | None, int] = dict.fromkeys((None, *flags.values()), 0)
    for kind in gates:
        distance, active = _gate_tail(tree, kind)
        for target in tails:
            tails[target] += distance + (active if target == flags[kind] else 1)
    commands = header_cost + prefix.evaluate(tails)
    if commands > _command_bound(real):
        return None
    return "".join(e.out)


#: Reads an ignored input byte into a zero cell, leaving it zero.
_SKIP = ",,,,,,,,"


def _leaf(entries: str) -> str:
    """Write ``entries`` rightward with the first 1 on the current cell.

    Ends on read cell ``Z_0 = D_0 + len + 1``; an all-zero leaf writes
    nothing, its cells already zero on both sides.
    """
    if "1" not in entries:
        return ""
    first, last = entries.index("1"), entries.rindex("1")
    stored = "".join("+>" if bit == "1" else ">" for bit in entries[first : last + 1])
    return stored + ">" * (len(entries) - last)


def _branch(entries: str, gaps: Sequence[int]) -> str:
    """Read the next input and write only the half it selects.

    Input cell ``P`` and else flag ``P-1``: the one-side starts on the
    cleared flag and ends on its ``Z_0`` with ``Z_0 - 1`` zero, so the else
    test there is skipped; the else side ends on its ``Z_0 - 1``.
    """
    if not gaps:
        return _leaf(entries)
    half = len(entries) // 2
    return (
        _SKIP * gaps[0]
        + ",<,,,,,,,+>[+<+"
        + _branch(entries[half:], gaps[1:])
        + "]<[+"
        + _branch(entries[:half], gaps[1:])
        + "<]>"
    )


def lookup_stream(table: str) -> str:
    """Store the table once and walk to the entry the inputs index.

    The first ``b = (k-3)//2`` of the k essential inputs branch in code, so
    each branch writes only its ``2^m``-entry block (``m = k - b``) at one
    char per entry plus its ones; the rest move over a zero region ``Z``
    one block length past the entries, ``2^place`` cells per set input.
    ``b`` balances ~22 chars a branch against the halved walk and return:
    on 40 random tables a table it is the shortest depth from n=5 to 16
    (notes/bf/proto3.py).  Mostly-1 tables store the complement.
    """
    n = _validate_truth_table(table)
    kept = essential_inputs(table, n)
    entries = read_at(table, kept, n)
    flip = entries.count("1") * 2 > len(entries)
    if flip:
        entries = entries.translate(str.maketrans("01", "10"))
    k = len(kept)
    split = max(0, (k - 3) // 2)
    positions = (-1, *kept)
    gaps = [positions[d + 1] - positions[d] - 1 for d in range(k)]
    parts = [_branch(entries, gaps[:split])]
    parts.extend(
        _SKIP * gaps[d] + ",[+" + ">" * (1 << (k - 1 - d)) + "],,,,,,,"
        for d in range(split, k)
    )
    parts.append(_SKIP * (n - 1 - kept[-1]))
    # Back to the entry; clear it after its bit to print the ASCII zeros.
    parts.append("<" * ((1 << (k - split)) + 1) + "+" * flip + ";[+];;;+;;+;;")
    return "".join(parts)


def classed_streams(table: str) -> list[str]:
    """Store one entry a sum and walk there by the shared or signed weights.

    :func:`lookup_stream` with no branch: interchangeable inputs move one
    shared weight a set bit, a negative weight moves at a 0.
    """
    projected = input_weights(table, _validate_truth_table(table))
    lookups = [counted_lookup(projected), *signed_lookups(projected)]
    return [_walked(lookup) for lookup in lookups if lookup is not None]


def _walked(lookup: WeightedLookup) -> str:
    """Return :func:`classed_streams`' program for one index."""
    entries = lookup.table
    flip = entries.count("1") * 2 > len(entries)
    if flip:
        entries = entries.translate(str.maketrans("01", "10"))
    back = "<" * (len(entries) + 1)
    reads = _walk(lookup.weights)
    return f"{_leaf(entries)}{reads}{back}{'+' * flip};[+];;;+;;+;;"


def _walk(weights: Sequence[int]) -> str:
    """Read an input a weight, moving right by it where the input counts."""
    return "".join(
        "," + "+" * (weight < 0) + "[+" + ">" * abs(weight) + "],,,,,,,"
        if weight
        else _SKIP
        for weight in weights
    )


def split_streams(table: str) -> list[str]:
    """Walk to a bit by the leading inputs, then store the block it picks.

    The bit moves past the first entries, whose offset the head has lost, and
    a branch on it writes one block for the later inputs to walk
    (:func:`~esolangs.generation.projection.chained_lookups`).
    """
    projected = input_weights(table, _validate_truth_table(table))
    return [
        _split(chain)
        for chain in chained_lookups(projected, lambda lookup: len(_walked(lookup)))
    ]


def _split(splits: Sequence[SplitLookup]) -> str:
    """Return :func:`split_streams`' program for one chain."""

    def block(entries: str) -> str:
        # Every entry's cell lies right of the first table's.
        first = entries.find("1")
        return ">" * (first if first >= 0 else len(entries) + 1) + _leaf(entries)

    swap = str.maketrans("01", "10")
    entries = splits[0].first.table
    if flip := entries.count("1") * 2 > len(entries):
        entries = entries.translate(swap)
    out = [_leaf(entries)]
    over = len(entries) + 1
    lead = 0
    for split in splits:
        # Ignored inputs after the last one read wait for the next walk.
        start, lead = lead, max(i for i, w in enumerate(split.first.weights) if w) + 1
        out.append(_walk(split.first.weights[start:lead]) + "<" * over)
        out.append("[+" + ">" * over + "+" + "<" * over + "]" + ">" * over)
        clear, held = split.blocks()
        if flip:
            clear, held = held, clear
        if flip := (clear + held).count("1") > len(clear):
            clear, held = clear.translate(swap), held.translate(swap)
        out.append("<+>[+<+" + block(held) + "]<[+" + block(clear) + "<]>")
        over = len(clear) + 1
    out.append(_walk(splits[-1].second.weights[lead:]) + "<" * over)
    return "".join(out) + "+" * flip + ";[+];;;+;;+;;"


def boolfuck(truth_table: str) -> str:
    """Return a native Boolfuck program for an MSB-first truth table."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        # Eight reads clear each unary counter cell: ASCII digits end with bit zero.
        reads = "+>" * n + "<" * n + "[,,,,,,,,>]" if n >= 3 else "," * (8 * n)
        flip = "+" if bit == "1" else ""
        return reads + flip + ";" + flip + ";;;+;;+;;"
    # An opening move only relabels cells on a uniform two-way tape.
    stored = (
        lookup_stream(truth_table),
        *classed_streams(truth_table),
        *split_streams(truth_table),
    )
    built = min(_unstored(truth_table), *stored, key=len).lstrip("<>")
    walked = walk(truth_table, n)
    return built if walked is None or len(built) <= len(walked) else walked


def _unstored(truth_table: str) -> str:
    """Return the shortest route that stores no table: tree, streams or gates."""
    programs = [_boolfuck_tree(truth_table)]
    programs.extend(
        candidate
        for candidate in (
            affine_stream(truth_table),
            normal_gates(truth_table),
        )
        if candidate is not None
    )
    return min(programs, key=len)


def _boolfuck_tree(truth_table: str) -> str:
    """Emit the flip-only decision tree over the stored bits."""
    n = _validate_truth_table(truth_table)
    weights, projected = input_weights(truth_table, n)
    essential = sum(map(bool, weights))
    # Cell 1 carries the answer's constant bits: every flag is 0 again there.
    out = _Emitter(result=2 * essential, carrier=1)

    out.read_inputs(weights)

    # A zero child needs no flag or body. Its skipped input cells are dead;
    # the omitted flag stays zero, including the printer's carrier at cell 1.
    body, _ = flag_tree_body(
        projected,
        tuple(range(essential)),
        out.pos,
        out.result,
        flip=True,
        fold_zero=True,
    )
    out.emit(body)
    out.pos = out.result

    # Print the ASCII answer byte: R, 0,0,0, 1,1, 0,0 (little-endian).
    out.printer()

    return "".join(out.out)


def boolfuck_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return boolfuck(request.table)
