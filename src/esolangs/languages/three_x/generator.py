"""3x Boolean program generator: a stack lookup or last-wins decision tree.

The lookup pushes answers in reverse order. A set input discards its row
weight from the stack using one ``v`` per pair.  From about seven inputs a
lookup storing two rows an entry is shorter: zeros end its blocks, so a loop
discards a whole one (:func:`_pair_lookup`).  Interchangeable inputs
share a weight, so a symmetric table pushes its answers by count.
Where the leading inputs leave only two tables, one lookup finds which and
stores the bit a second reads first, and so on (:func:`_split`; ``f ^ g ^ h``
over thirds at n=15: 518 chars, 1,476 as two).  A table that
few states answer (:mod:`esolangs.generation.machine`) stores their moves as
variables and walks them, five characters an input (:func:`_walk`; n=12 two
adjacent ones: 177 chars against 2,731).

In the tree each ``?`` reads one bit, scaled to 3 or 0 and stored under a key from
``_constants``; the result variable carries the same encoding and the closing
``x`` divides it back to a digit.  A node writes its ``bit == 0`` half
unguarded and its ``bit == 1`` half inside ``( ... )``, so no branch tests a
complement; a constant subtree, or one equal to a bit under it, is one write.
3x has no call or goto, so a repeated block of at least ``_SHARE_MIN`` rows
sets a flag in the tree and is written once after it, guarded by that flag.

Size:
    Worst 2T+11n+11 chars through six inputs, then about 5T/4; n=10 parity: 113 chars,
    n=10 and: 104 chars, n=10 random 1847: 1,471 chars.
    Constants: n + 3 chars and n + 1 commands.

Decisions:
    Shares are chosen by ``_gain`` from counts and lengths, no trial
    emission.  It gives up the 46 of 65,536 n=4 tables a greedy trial found
    (at most 5 characters each) and is within 1.4% of that greedy loop on
    148 tables, n=4..8.  A greedy input order saves 2.2% at n=8, under the
    10% bar.
"""

from collections import Counter
from dataclasses import dataclass
from enum import Enum, auto
from fractions import Fraction
from itertools import count

from esolangs.generation.helpers import (
    _validate_truth_table,
    constant_span_test,
    in_input_order,
    subtree_ids,
)
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import (
    InputProjection,
    SignedSum,
    WeightedLookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["three_x"]


_ZERO = "333x"  # (3 - 3) / 3
_ONE = "3333x3x"  # (3 - 0) / 3


# 3x's only literal is ``3`` and its only arithmetic is ``x`` (replace the
# top three items ``a, b, c`` with the exact rational ``(c - b) / a``), so a
# constant is a program of the grammar ``C ::= 3 | C C C x``.  A variable key
# only has to be distinct, and keys are 64% of an emitted program, so key
# ``k`` is a named family, not 0, 1, 2, ... (base-3 names cost 4 to 45
# characters for the first ten): ``3``, then ``_ZERO`` wrapped once per
# binary digit of ``k`` after its leading one -- ``c / 3 - 1`` for a 0,
# ``1 - c / 3`` for a 1, each 3 characters.  Every value stays within 3/2,
# so two wrapped words can meet only through the same sign, which strips
# one wrapper from both; a word reaching 0 needs a 3; and the opposite
# signs need two values summing to 6.  Keys are therefore distinct, and key
# ``k`` costs ``4 + 3 * (bit_length(k) - 1)`` characters: the shortest
# grammar enumeration's lengths (1, 4, 7, 7, 10 x4, ...) without the search.
def _constant(k: int) -> str:
    """Return key ``k``'s constant program; values are distinct per ``k``."""
    if k == 0:
        return "3"
    code = _ZERO
    for digit in bin(k)[3:]:
        code = "33" + code + "x" if digit == "0" else "3" + code + "3x"
    return code


def _constants(count: int) -> list[str]:
    """Return the first ``count`` constant programs."""
    return [_constant(k) for k in range(count)]


#: From ``[b]``, leave ``3b``.  A set bit is stored as 3 so that copying a
#: bit into the result lands on the result's own 3-or-0 encoding.
_SCALE = "3" + _ZERO + _ONE + "x#" + _ZERO + "#x"


class _Kind(Enum):
    """The kind of one piece of the emit stream.

    Declared in the same order as the variable names these replace
    (``"bit" < "flag" < "result"``), so sorting names by
    ``kind.value`` keeps the cheapest-key assignment byte-identical.
    """

    BIT = auto()
    FLAG = auto()
    RESULT = auto()
    TEXT = auto()


@dataclass(frozen=True)
class _Piece:
    """One unit of the emit stream: verbatim text or a named variable.

    ``text`` carries the literal for :attr:`_Kind.TEXT`; ``depth`` carries
    the variable's tree depth for the other kinds.
    """

    kind: _Kind
    text: str = ""
    depth: int = 0


#: The result variable's marker; the other variables are ``_Piece`` values
#: with kind BIT or FLAG and their tree depth.
_RESULT = _Piece(_Kind.RESULT)


class _Top(Enum):
    """What the emitted code leaves on top of the 3x stack inside a guard.

    ``(`` does not pop its condition, and a nested guard's two exits both
    leave a zero; a write leaves the top alone, so it is always known -- and
    it is what closing the guard costs, nothing or ``33x``, against ``333x``
    from a clean stack.  Nothing is popped: every snippet pushes its own
    operands, so the left-over junk is never read.
    """

    CLEAN = auto()  # program start: nothing known is on top
    THREE = auto()  # the guard's own nonzero condition is on top
    ZERO = auto()  # a nested guard closed; both exits left a zero


#: Fewest rows of a block worth sharing.
_SHARE_MIN = 4


def three_x(truth_table: str) -> str:
    """Build a 3x program computing the given truth table.

    ``truth_table`` is a binary string of length ``2**n`` indexed by the
    inputs (most significant first).  The tree splits in input order.
    """
    n = _validate_truth_table(truth_table)
    if truth_table.count(truth_table[0]) == len(truth_table):
        return "?" * n + f"[{truth_table[0]}]"
    split = map(_split, split_chains(truth_table, n))
    found = machine(truth_table)
    walk = [] if found is None else [_walk(found, n)]
    best = in_input_order(truth_table, _three_x_ordered)
    return min([best, *split, *walk], key=len)


def _value(code: str) -> Fraction:
    """Return what a constant program pushes."""
    stack: list[Fraction] = []
    for command in code:
        if command == "3":
            stack.append(Fraction(3))
        else:
            a, b, c = stack[-3:]
            stack[-3:] = [(c - b) / a]
    return stack[0]


def _codes(states: int) -> list[str]:
    """Return a constant a state, its answer's key and two move keys apart.

    State ``s`` keeps its move on bit ``x`` under ``(x - s) / 3`` and its
    answer under ``s``; a constant whose keys another state holds is passed.
    """
    codes: list[str] = []
    taken: set[Fraction] = set()
    for code in map(_constant, count()):
        value = _value(code)
        keys = {value, -value / 3, (1 - value) / 3}
        if len(keys) == 3 and not keys & taken:
            codes.append(code)
            taken |= keys
        if len(codes) == states:
            break
    return codes


def _walk(found: Machine, n: int) -> str:
    """Return the program walking a state machine, five characters an input.

    The state on top and the bit read make the next state's key.  An unset key
    reads 3, the first constant, which the likeliest target takes unwritten.
    """
    states = len(found.answers)
    moves = [to for row in found.moves for to in row]
    ranked = sorted(range(states), key=lambda state: -moves.count(state))
    code = dict(zip(ranked, _codes(states), strict=True))
    parts = [
        "3" + code[state] + bit + "x" + code[to] + "v"
        for bit, row in zip((_ZERO, _ONE), found.moves, strict=True)
        for state, to in enumerate(row)
        if to is not None and code[to] != "3"
    ]
    parts += [
        code[state] + (_ONE if answer else _ZERO) + "v"
        for state, answer in enumerate(found.answers)
        if answer is not None
    ]
    return "".join(parts) + code[found.start] + "3#?x^" * n + "^!"


#: A key no lookup's pops or pair tests name: -4/3.
_KEPT = _constant(4)
#: Make keys 0 and 3, which a stack lookup's pops write, read as unset.
_UNBIND = _ZERO + "3v" + "33v"


def _split(chain: tuple[str, ...]) -> str:
    """Store each table's answer where the next one's lookup takes its first read.

    A lookup's leftovers stay under the next one's entries, which it never
    pops past.  A pair lookup needs unset keys, so only the first or the last
    is one, and the last then unbinds what a stack lookup wrote.
    """
    stages = [_staged(table) for table in chain]
    (stacks, pairs), (later, wide) = stages[0], stages[-1]
    # A middle one reads the bit, then stores its own over it.
    middle = "".join(
        min(lookups, key=len).replace("?", _KEPT + "^", 1) + _KEPT + "#v"
        for lookups, _ in stages[1:-1]
    )
    firsts = [(min(stacks, key=len), [*later, *(_UNBIND + p for p in wide)])]
    firsts += [(first, later) for first in pairs]
    return min(
        (
            first
            + _KEPT
            + "#v"
            + middle
            + min(seconds, key=len).replace("?", _KEPT + "^", 1)
            + "!"
            for first, seconds in firsts
        ),
        key=len,
    )


def _staged(table: str) -> tuple[list[str], list[str]]:
    """Return the stack and pair lookups with the answer left unprinted."""
    projected = input_weights(table, len(table).bit_length() - 1)
    plain = SignedSum(projected.weights, 0, projected.table)
    stacks = [_stack_lookup(s) for s in [plain, *signed_sums(projected)]]
    used = sum(map(bool, projected.weights))
    pairs = [_pair_lookup(projected)] if used > 2 else []
    return [p.removesuffix("!") for p in stacks], [p.removesuffix("!") for p in pairs]


def _three_x_ordered(truth_table: str, perm: tuple[int, ...]) -> str:
    """Emit one input order's 3x program; see :func:`three_x`."""
    n = _validate_truth_table(truth_table)

    # A table that ignores some of its inputs is a smaller table: the tree
    # tests only the essential ones, and an ignored input is read and
    # dropped on the stack rather than stored.  The tree would fold an
    # ignored input anyway (identical output over 39 tables, n=2..8, on the
    # default, width and balance paths); reducing first is for build time,
    # 0.115 s against 0.972 s at n=12 with two ignored inputs (the reduced
    # build is 0.008 s, 2026-10-21).
    essential = essential_inputs(truth_table, n) or [0]
    table = truth_table
    if len(essential) < n:
        table = read_at(truth_table, essential, n)

    tree = _three_x_build(table, perm, essential, n)
    projected = InputProjection(n, tuple(perm[i] for i in essential), table).weighted()
    plain = SignedSum(projected.weights, 0, projected.table)
    candidates = [tree, _stack_lookup(plain)]
    if len(essential) > 2:
        candidates.append(_pair_lookup(projected))
    # Interchangeable inputs share a weight, a class of g a digit of g + 1
    # values: majority at n=12 3,895 -> 150 chars.
    candidates += map(_stack_lookup, signed_sums(projected))
    return min(candidates, key=len)


def _stack_lookup(lookup: SignedSum) -> str:
    """Push the answers, then discard each set input's weight of stack entries.

    A negative weight's go on a 0: the guard is ``(bit - 1) / 3``.
    """
    weights, _, table = lookup
    ones = table.count("1")
    # The complemented decoder costs four fewer characters. See
    # [ablations.stack_lookup] for the measured crossover against the tree.
    flipped = ones + 5 < len(table) - ones + 9
    zero, one = ("3", "3^") if flipped else ("3^", "3")
    payload = table[::-1].translate({ord("0"): zero, ord("1"): one})
    # Set key 3 to zero before pushing: 3^ is zero and 3 is three.
    parts = ["3" + _ZERO + "v", payload]
    for weight in weights:
        if weight:
            # v drops two values. At an odd weight the first pair includes the
            # test bit. Even weights discard it first. Both guard exits leave zero.
            size = abs(weight)
            drop = ("3v" if size % 2 == 0 else "") + "v" * ((size + 1) // 2)
            test = "?" if weight > 0 else f"33{_ZERO}3x?x"
            parts.append(test + "(" + drop + _ZERO + ")3v")
        else:
            parts.append("?3v")
    parts.append("3#3x!" if flipped else "3#" + _ZERO + "#x!")
    return "".join(parts)


#: Make ``3^`` 1, ``3^^`` 2/3 and ``3^^^`` 7/3, so ``k`` carets push symbol ``k``.
_CHAIN = "33333x3xv3^33^3xv3^^3^3^^3xv"
#: ``(s - u) / 3`` for each symbol ``u``, then bit ``s``, in ``_CHAIN``'s terms.
#: Pops rebind 0, so it alone is spelled without them, after the last pop.
_PAIR_KEYS = (
    ("33333xx", "333^x"),
    ("33^333xx", _ZERO),
    ("333^^^x", "33^^3^x"),
    ("333^^x", "33^^^3^x"),
)


def block_inputs(steps: int) -> int:
    """Return how many of the ``steps`` inputs above the pair discard whole blocks.

    A block above another ends in a zero, 4 characters.  An input over ``k``
    blocks takes ``5k + 4`` characters, over ``w`` entries about ``w/2 + 11``.
    The smallest block keeps two entries.
    """
    return min(
        range(steps),
        key=lambda h: 9 * ((1 << h) - 1) - 7 * h + (1 << steps - h - 1),
    )


def _pair_lookup(projected: WeightedLookup) -> str:
    """Push two rows an entry, discard by blocks, then look the pair up.

    Entries are nonzero, so ``(v)`` pops a block's pairs up to the zero that
    ends it, from an even count.  The last essential bit and the entry left
    on top form a key; a variable is 3 until set, and 3 prints as 0.
    """
    weights, table = projected
    select = max(i for i, weight in enumerate(weights) if weight)
    pairs = [table[i : i + 2] for i in range(0, len(table), 2)]
    ranked = sorted(sorted(set(pairs)), key=pairs.count, reverse=True)
    symbol = {pair: "3" + "^" * rank for rank, pair in enumerate(ranked)}
    steps = (len(pairs) - 1).bit_length()
    block = len(pairs) >> block_inputs(steps)
    parts = [_CHAIN]
    late = ""
    for pair, keys in zip(ranked, _PAIR_KEYS, strict=False):
        for bit, key in zip(pair, keys, strict=True):
            if bit == "1" and key == _ZERO:
                late = 2 * _ZERO + "v"
            elif bit == "1":
                parts.append(key + _ZERO + "v")
    stored = [
        "".join(symbol[p] for p in pairs[i : i + block][::-1])
        for i in range(0, len(pairs), block)
    ]
    parts.append(_ZERO.join(reversed(stored)))
    for weight in weights[:select]:
        entries = weight // 2
        if not entries:
            parts.append("?3v")
        elif entries >= block:
            # The last block's zero closes the guard.
            drop = "v".join(["3(v)"] * (entries // block))
            parts.append(f"?({drop})3v")
        else:
            drop = "v" if entries == 1 else "3v" + "v" * (entries // 2)
            parts.append(f"?({drop}{_ZERO})3v")
    ignored = "?3v" * (len(weights) - 1 - select)
    parts.append(f"{late}3#?x^{ignored}3#3x!")
    return "".join(parts)


def _gain(rows: int, uses: int) -> int:
    """Return the characters saved by sharing a ``rows``-row block ``uses`` times.

    A row costs about 7 characters inline; a use costs a flag write, about
    10, and the flag's guarded copy of the block costs 80 more than one
    inline copy.  Fitted on the module's sample, mostly repeated-block
    tables: the greedy loop saved 13.8%, this 12.6%.  No closed form exists:
    a key's length depends on its global use rank and a block's cost on its
    content, so exact means trial emission.  Greedy substitution fixes the
    reference cost the same way (Apostolico & Lonardi, Proc. IEEE 88(11), 2000).
    """
    return (uses - 1) * 7 * rows - 10 * uses - 80


def _shared_blocks(table: str, width: int) -> tuple[str, ...]:
    """Return the repeated aligned blocks worth sharing, best gain first.

    A block is a candidate when it is non-constant, at least ``_SHARE_MIN``
    rows and seen twice.  Candidates are taken once, in order of gain, and
    count only the uses not already inside a taken block's uses.
    """
    if width <= _SHARE_MIN.bit_length() - 1:
        return ()
    ids = subtree_ids(table)
    at: dict[int, list[int]] = {}
    blocks: dict[int, str] = {}
    for rows in (2**k for k in range(_SHARE_MIN.bit_length() - 1, width)):
        depth = width - rows.bit_length() + 1
        for offset, key in enumerate(ids[depth]):
            if key >= 2:
                lo = offset * rows
                if key not in at:
                    at[key] = []
                    blocks[key] = table[lo : lo + rows]
                at[key].append(lo)
    taken: list[str] = []
    covered = bytearray(len(table))
    for key in sorted(
        (key for key, los in at.items() if len(los) > 1),
        key=lambda key: -_gain(len(blocks[key]), len(at[key])),
    ):
        block = blocks[key]
        rows = len(block)
        free = [lo for lo in at[key] if not any(covered[lo : lo + rows])]
        if _gain(rows, len(free)) > 0:
            taken.append(block)
            for lo in free:
                covered[lo : lo + rows] = b"\1" * rows
    return tuple(taken)


def _three_x_build(
    table: str,
    perm: tuple[int, ...],
    essential: list[int],
    n: int,
) -> str:
    """Return the shorter of the plain tree and the tree sharing blocks.

    A block that repeats is shared when deferring it pays: see
    :func:`_three_x_emit` and :func:`_shared_blocks`.
    """
    plain = _three_x_emit(table, perm, essential, n, ())
    shares = _shared_blocks(table, len(essential))
    if not shares:
        return plain
    return min(plain, _three_x_emit(table, perm, essential, n, shares), key=len)


class _Emitter:
    """Builds the tree's pieces; ``flag_of`` maps shared blocks to their flag."""

    def __init__(
        self, table: str, essential: list[int], shares: tuple[str, ...]
    ) -> None:
        self.table = table
        self.essential = essential
        self.width = len(essential)
        self.constant = constant_span_test(table)
        self.shares = shares
        self.flag_of = {block: i for i, block in enumerate(shares)}
        self.pieces: list[_Piece] = []
        self.patterns: dict[tuple[int, int], str] = {}
        self.top = _Top.CLEAN

    def pattern(self, rows: int, level: int) -> str:
        """Return the column a span of ``rows`` reads at its ``level``."""
        if (rows, level) not in self.patterns:
            half = rows >> (level + 1)
            self.patterns[rows, level] = ("0" * half + "1" * half) * (
                rows // (2 * half)
            )
        return self.patterns[rows, level]

    def write(self, value: str, var: _Piece = _RESULT) -> None:
        self.pieces.append(var)
        self.pieces.append(_Piece(_Kind.TEXT, ("3" if value == "1" else _ZERO) + "v"))

    def copy(self, level: int) -> None:
        self.pieces.append(_RESULT)
        self.pieces.append(_Piece(_Kind.BIT, depth=self.essential[level]))
        self.pieces.append(_Piece(_Kind.TEXT, "^v"))

    def open(self) -> None:
        self.pieces.append(_Piece(_Kind.TEXT, "^("))
        self.top = _Top.THREE

    def close(self) -> None:
        self.pieces.append(
            _Piece(_Kind.TEXT, ("" if self.top is _Top.ZERO else "33x") + ")")
        )
        self.top = _Top.ZERO

    def settle(self, state: tuple[str, ...], keep: int = -1) -> tuple[str, ...]:
        """Clear every flag but ``keep``, writing only where it may be set."""
        out = list(state)
        for i in range(1, len(state)):
            want = "1" if i - 1 == keep else "0"
            if out[i] != want:
                self.write(want, _Piece(_Kind.FLAG, depth=i - 1))
                out[i] = want
        return tuple(out)

    def build(
        self, lo: int, hi: int, depth: int, state: tuple[str, ...]
    ) -> tuple[str, ...]:
        """Emit rows ``[lo, hi)``; return the result's and flags' values after.

        ``""`` means a value depends on bits below, which only costs the
        caller's next sibling its skipped writes.  A node whose halves are
        equal is its first half.
        """
        table = self.table
        if self.flag_of:
            keep = self.flag_of.get(table[lo:hi], -1)
            if keep >= 0:
                return self.settle(state, keep)
        if self.constant(lo, hi):
            state = self.settle(state)
            if table[lo] != state[0]:
                self.write(table[lo])
            return (table[lo], *state[1:])
        span = table[lo:hi]
        for level in range(depth, self.width):
            column = self.pattern(hi - lo, level - depth)
            if span == column:
                self.copy(level)
                return ("", *self.settle(state)[1:])

        mid = (lo + hi) // 2
        if table[lo:mid] == table[mid:hi]:
            return self.build(lo, mid, depth + 1, state)
        first = self.build(lo, mid, depth + 1, state)
        self.pieces.append(_Piece(_Kind.BIT, depth=self.essential[depth]))
        self.open()
        second = self.build(mid, hi, depth + 1, first)
        self.close()
        return tuple(x if x == y else "" for x, y in zip(first, second, strict=True))

    def emit_all(self) -> list[_Piece]:
        """Return the tree, each shared block under its flag, then the output."""
        table, shares = self.table, self.shares
        # Every flag starts set, as an unset variable reads 3.
        self.build(0, 2**self.width, 0, ("1",) * (1 + len(shares)))
        self.flag_of.clear()
        for i, block in enumerate(shares):
            size = len(block)
            lo = next(
                at
                for at in range(0, len(table), size)
                if table[at : at + size] == block
            )
            self.pieces.append(_Piece(_Kind.FLAG, depth=i))
            self.open()
            self.build(lo, lo + size, self.width - size.bit_length() + 1, ("",))
            self.close()
        self.pieces.append(_Piece(_Kind.TEXT, "3" + _ZERO))
        self.pieces.append(_RESULT)
        self.pieces.append(_Piece(_Kind.TEXT, "^x!"))
        return self.pieces


def _read_head(pieces: list[_Piece], perm: tuple[int, ...], n: int) -> list[_Piece]:
    """Return the input reads, storing a scaled bit only where the tree names it.

    The reads run in stream order and only the store target moves: stream
    input ``i`` goes into the name the tree tests at depth ``perm.index(i)``.
    """
    named = {piece for piece in pieces if piece.kind is not _Kind.TEXT}
    depth_of = {stream: depth for depth, stream in enumerate(perm)}
    head: list[_Piece] = []
    for i in range(n):
        head.append(_Piece(_Kind.TEXT, "?"))
        depth = depth_of[i]
        bit = _Piece(_Kind.BIT, depth=depth)
        if bit in named:
            head.extend([_Piece(_Kind.TEXT, _SCALE), bit, _Piece(_Kind.TEXT, "#v")])
    return head


def _key_pieces(pieces: list[_Piece]) -> str:
    """Render ``pieces``, giving the cheapest key to the most-read name.

    Every use pays its key's length, so this is a rearrangement, and the deep
    tree levels -- read exponentially more often -- take the short end on
    their own.
    """
    uses = Counter(piece for piece in pieces if piece.kind is not _Kind.TEXT)
    order = sorted(uses, key=lambda name: (-uses[name], name.kind.value, name.depth))
    keys = dict(zip(order, _constants(len(order)), strict=True))
    return "".join(
        keys[piece] if piece.kind is not _Kind.TEXT else piece.text for piece in pieces
    )


def _three_x_emit(
    table: str,
    perm: tuple[int, ...],
    essential: list[int],
    n: int,
    shares: tuple[str, ...],
) -> str:
    """Emit the tree with stored 3 and an unset result both meaning one.

    Each block in ``shares`` is written once, after the tree, under its own
    flag; the tree only sets that flag where the block would sit.  A flag is
    unset (3) at the start and any other leaf clears it, so the last write
    wins as it does for the result.
    """
    body = _Emitter(table, essential, shares).emit_all()
    return _key_pieces(_read_head(body, perm, n) + body)


def three_x_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return three_x(request.table)
