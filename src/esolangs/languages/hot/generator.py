"""Hot Boolean program generator.

AA0 uses the input marker to select the next bit, which chooses between two subtrees.
Equal halves use A0 twice and keep one subtree. A bit over two constants may instead
pass itself through one drain (:func:`_split`; first input alone: 101 to 81 chars at
n=12). Inputs the table cannot tell apart share a weight instead, each 0
dropping that many entries of a flat list, an atom an output by a count a class
(:func:`_counted`, [ablations.class_weights]).  A negative weight drops on a
1.  Every table also races :func:`_shared`,
which spells each distinct subtable once, and :func:`lookup`, which stores every entry.
Where the leading inputs leave only two tables, one list finds which and its
entry stands for a second's first read (:func:`_halves`).
A rest that splits again takes another.
A table few states answer walks them, one row of reading terms repeated
(:mod:`esolangs.languages.hot.walk`; two adjacent ones 466 -> 141 chars at n=12,
[ablations.state_machine]).  Two numbers' bits are taken in step: a < b
1,124 -> 232 chars.
All routes emit the framed output after the last read.

Size:
    Worst 13, 29, 67 and 141 chars at n=1..4, then the lookup's T/2+O(log n).
    n=10 random 1847: 661 chars.
    n=8 majority: 80 chars, n=8 zero: 35 chars.  The shared route pays per
    distinct subtable: on a narrow mod-3 counter 305 chars at n=8 (2,301 as
    a tree), 493 at n=12 (36,855) and 681 at n=16 (589,815).
"""

from collections.abc import Sequence
from itertools import groupby

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output
from esolangs.generation.projection import (
    WeightedLookup,
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.languages.hot.walk import numeral, paired_walk, walked
from esolangs.runtime._program import Program

_LEAVES = {"0": "DCC", "1": "DDC"}


def _tree(table: str) -> str:
    """Emit one read per level, keeping equal siblings once."""
    ids = subtree_ids(table)
    n = len(ids) - 1
    pieces: list[str] = []
    pending: list[tuple[int, int] | str] = [(0, 0)]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            pieces.append(item)
            continue
        depth, slot = item
        if depth == n:
            pieces.append(_LEAVES[table[slot]])
            continue
        level = depth + 1
        lo, hi = 2 * slot, 2 * slot + 1
        if ids[level][lo] == ids[level][hi]:
            pieces.append("A0A0")
            pending.append((level, lo))
        elif level < n and {ids[level][lo], ids[level][hi]} == {0, 1}:
            pieces.append(_split(n - level, ids[level][hi]))
        else:
            # AA0 hi lo -> A 1 0 hi lo -> 1 bit 0 hi lo -> bit hi lo.
            pieces.append("AA0(")
            pending.extend((")", (level, lo), ")(", (level, hi)))
    return "".join(pieces)


def _split(count: int, one: int) -> str:
    """Read a bit, drain ``count`` inputs, print the constant the bit chose.

    ``A0A T`` drops the marker and gives T the bit b; ``T = S (K E) (S (S I
    (K P)) (K Q))`` is ``E (b P Q)``, the drain E written once, not per branch.
    """
    drain = "A0A0" * count
    high, low = _LEAVES[str(one)], _LEAVES[str(1 - one)]
    written = f"AA0({drain}{high})({drain}{low})"
    shared = f"A0A(S(K({drain}))(S(S(0K)(K({high})))(K({low}))))"
    return min(written, shared, key=len)


def _dropper(weight: int) -> str:
    """``d s x_1 .. x_weight = s``: ``S (K K)`` adds a dropped argument."""
    return "S(KK)(" * (weight - 1) + "K" + ")" * (weight - 1)


def _counted(classed: WeightedLookup) -> str:
    """Drop each 0's weight from a flat list of the outputs, highest first.

    A read is ``S(AA0) d s``: the bit picks ``s`` on 1 and ``d s``, which
    drops its weight's entries, on 0.  A run of one weight iterates it by a
    numeral when shorter.  The entry left is a :data:`_PAIRS` code.
    """
    parts: list[str] = []
    for weight, run in groupby(classed.weights):
        count = len(list(run))
        if not weight:
            parts.append("A0A0" * count)
            continue
        dropper = _group(_dropper(abs(weight)))
        # λs. AA0 (d s) s drops at a 1 instead.
        step = f"S(S(K(AA0)){dropper})(0K)" if weight < 0 else f"S(AA0){dropper}"
        parts.append(min(f"{step}(" * count, f"{numeral(count)}({step})(", key=len))
    text = "".join(parts) + _PAIR_HIGH
    stored = "".join(_PAIRS[bit * 2] for bit in reversed(classed.table))
    return f"D{text}{')' * (text.count('(') - text.count(')'))}{stored}"


#: ``STEP k d s = k (W d) (AA0 s (d s))`` with ``W d f = d (d f)``: from
#: ``(d, s) = (D_m, Sel)`` it builds the next level's dropper ``D_2m``
#: and selector, which reads a bit and on 0 drops the m-entry high half.
_STEP = "S(S(KS)(S(K(S(KS)))(S(K(S(KK)))(S(S(KS)K)(K(S(S(KS)K)(0K)))))))(K(S(AA0)))"


#: ``IGN k d s = k d (A0A0 s)``: an ignored input's level reads a bit and
#: keeps the dropper.
_IGNORE = "S(S(KS)(S(K(S(KS)))(S(KK))))(K(K(A0A0)))"


#: The two answers of a pair, at last input 0 then 1, as one combinator.
_PAIRS = {"00": "C", "01": "B", "10": "0", "11": "D"}
#: Readers for input 1 and 0: each applied to a :data:`_PAIRS` code prints its
#: answer and halts whatever entries follow.  The shortest with one atom a
#: code, by exhaustive search over terms of six atoms.
_PAIR_HIGH = "S(SS(CB))0"
_PAIR_LOW = "S(S(KB))(CC)"


def lookup(truth_table: str) -> str:
    """Print the frame, then select the indexed entry from a stored list.

    ``D N STEP 0 K c`` then every entry, high index first: the numeral N
    iterates :data:`_STEP` from the dropper ``K`` and the continuation
    ``c``.  An entry is a :data:`_PAIRS` code for two rows, and ``c`` reads
    the last input to pick the code's reader: T/2+110 characters and N, at most
    32 log2 n + 2.  An
    ignored input's level costs 40 characters, so the list over every input
    races the one over the essential inputs.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    full = _listed(truth_table, list(range(n)), n)
    return min(full, _listed(truth_table, kept, n), key=len) if kept else full


def _listed(truth_table: str, kept: list[int], n: int) -> str:
    """Return :func:`lookup`'s program over ``kept``, one input at least.

    With ignored inputs the levels, input 0 innermost, are ``λt.`` over
    numerals of t for runs of kept inputs and :data:`_IGNORE` for the rest,
    applied to STEP; those past the last kept one are read by ``c``.
    """
    kept, levels, (reader, stored) = _coded(truth_table, kept, n)
    if not levels:
        return f"D{reader}{stored}"
    if len(kept) == levels:
        return f"D{numeral(levels)}({_STEP})0K{reader}{stored}"
    return f"D{_levels(kept, levels)}({_STEP})K{reader}{stored}"


def _coded(
    truth_table: str, kept: list[int], n: int
) -> tuple[list[int], int, tuple[str, str]]:
    """Return the inputs kept, the last apart, its reader and the pair codes."""
    entries = read_at(truth_table, kept, n)
    stored = "".join(
        _PAIRS[entries[at : at + 2]] for at in range(len(entries) - 2, -1, -2)
    )
    *kept, levels = kept
    skip = "A0A0" * (n - 1 - levels)
    high, low = (
        f"{skip}({reader})" if skip else reader for reader in (_PAIR_HIGH, _PAIR_LOW)
    )
    return kept, levels, (f"(AA0({high})({low}))", stored)


def _levels(kept: list[int], levels: int, before: str = "") -> str:
    """Return ``λt. levels``, input 0 innermost.

    A run is ``S N rest``, an ignored input ``S(K IGN) rest``, and a t-free
    innermost tail ``K(tail)``.  Input 0's level may be ``before``, over t.
    """
    tail, i = "0", int(before != "")
    while not before and i < levels and i not in kept:
        tail, i = _IGNORE + _group(tail), i + 1
    chain = before or "K" + _group(tail)
    while i < levels:
        run = i
        while i < levels and i in kept:
            i += 1
        if i > run:
            chain = f"S({numeral(i - run)})({chain})"
        while i < levels and i not in kept:
            chain, i = f"S(K({_IGNORE}))({chain})", i + 1
    return chain


#: ``ABS k p s = k (DBL p) (p (λu. p (λv. AA0 v u) s) s)``: Kiss's step, from
#: the absorber ``p`` of m entries and their selector to those of 2m.
_ABSORB = (
    "S(S(KS)(S(K(S(KS)))(S(K(S(KK)))(S(S(KS)K)(K(S(S(KS)K)(0K)))))))"
    "(K(S(S(KS)(S(S(KS)K)(S(S(KS)(S(KK)(S(KS)(S(S(KS)K)(K(S(K(S(AA0)))K))))))"
    "(KK))))(K(0K))))"
)


#: ``λF p s. p (λu. p (λv. F (λx. x v u)) s) s``: the level of an input whose
#: read is the entry ``x`` that ``F`` absorbs a list and chooses.
_CHOOSE = (
    "S(S(KS)(S(K(S(KS)))(S(K(S(S(KS)K)))(S(S(KS)(S(K(S(KS)))(S(K(S(KK)))"
    "(S(K(S(KS)))(S(K(S(S(KS)K)))(S(KK)(S(S(KS)(S(KK)(S(KS)K)))(K(S(K(S(S(KS)"
    "(S(K(S(0K)))K))))(S(KK)K))))))))))(K(KK))))))(K(K(0K)))"
)


def _halves(tables: Sequence[str]) -> str:
    """Absorb a table, whose entry chosen stands for the next one's first read.

    An entry ``x`` is ``K`` or ``0``, a read bit's 1 or 0, so ``S x`` in place
    of the first level's continuation is ``AA0 s (d s)`` with ``x`` read.  An
    absorbed list leaves none of its entries in front of the last one's.
    """
    *leads, rest = tables
    first = found = ""
    for table in leads:
        inputs = len(table).bit_length() - 1
        found_at = essential_inputs(table, inputs)
        if first:
            first = f"S(K({_CHOOSE}))(S({first})(K(S(KS)K)))"
        first = _levels(found_at, inputs, first)
        found = read_at(table, found_at, inputs) + found
    later = len(rest).bit_length() - 1
    kept, last, stored = _coded(rest, essential_inputs(rest, later), later)
    chain = ""
    for wanted, run in groupby(range(1, last), lambda i: i in kept):
        count = len(list(run))
        steps = [f"{numeral(count)}({_STEP})"] if wanted else [_IGNORE] * count
        for step in steps:
            chain = f"S(K({step}))({chain})" if chain else step
    held = f"S(S(K({chain}))S)(KK)" if chain else "SS(KK)"
    reader, entries = stored
    found = found.translate(str.maketrans("01", "0K"))
    return f"D{first}({_ABSORB})(S(KS)K)(S({held})(K{reader})){found}{entries}"


def hot(truth_table: str) -> str:
    """Build a Hot program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return "A0A0" * n + _LEAVES[bit]
    best = min(_tree(truth_table), lookup(truth_table), key=len)
    if (classed := counted_lookup(input_weights(truth_table, n))) is not None:
        best = min(best, _counted(classed), key=len)
    signed = map(_counted, signed_lookups(input_weights(truth_table, n)))
    # The last input is read by the list's reader, so it cannot be the bit.
    halves = map(_halves, split_chains(truth_table, n))
    best = min([best, *signed, *halves], key=len)
    kept = essential_inputs(truth_table, n)
    walk = walked(read_at(truth_table, kept, n), kept, n, _select, _LEAVES)
    if walk is not None:
        best = min(best, walk, key=len)
    if n % 2 == 0 and (pairs := paired_walk(truth_table, n, _select, _LEAVES)):
        best = min(best, pairs, key=len)
    return _shared(truth_table, len(best)) or best


#: Shortest selectors ``λa_0 .. a_{w-1}. a_j`` by (w, j) that the generic
#: spellings miss, found by exhaustive search through 12 characters.
_SELECTORS = {
    (4, 0): "S(SSS(KK)K)K",
    (4, 1): "SSS(KK)K",
    (5, 2): "SSSSS(KK)K",
    (5, 3): "SSK(KK)",
    (6, 3): "SSSSSSS(KK)K",
}


def _wrap(term: str, times: int) -> str:
    """λa. term, ``times`` times: ``K term`` drops one argument."""
    if times and len(term) == 1:
        term, times = "K" + term, times - 1
    return "K(" * times + term + ")" * times


def _select(width: int, j: int) -> str:
    """λa_0 .. a_{width-1}. a_j; later arguments pass through to a_j."""
    rest = width - 1 - j
    if rest == 0:
        # 0 x y = y; 0K is I without S, which would need a second argument.
        options = ["0K" if j == 0 else _wrap("0", j - 1)]
    else:
        # S(KK)c a = K (c a): one more argument dropped after a_j.
        core = "K" if rest == 1 else "S(KK)(" * (rest - 2) + "S(KK)K" + ")" * (rest - 2)
        options = [_wrap(core, j)]
    for (w, k), term in _SELECTORS.items():
        if width - w == j - k >= 0:
            options.append(_wrap(term, j - k))
    return min(options, key=len)


def _group(term: str) -> str:
    return term if len(term) == 1 else f"({term})"


def _shared(truth_table: str, limit: int) -> str | None:
    """One read a distinct subtable, applied flat, if shorter than ``limit``.

    The program is ``P_0 P_1 .. P_n``: ``P_d`` lists level d's distinct
    subtables, each ``AA0 h l`` with h and l selectors over level d+1's
    list, and ``P_n`` the leaves.  A read keeps h or l, which keeps one
    term of the next list and passes the rest of the program on.  The last
    level may print its leaves directly instead.  Every path reads every
    input.  Building stops once the text reaches ``limit``.
    """
    levels, leaves = subtable_levels(truth_table)
    n = len(levels)
    best = None
    for direct in (False, True):
        parts, length = [], -2
        for depth, pairs in enumerate(levels):
            width = len(levels[depth + 1]) if depth + 1 < n else len(leaves)
            for zero, one in pairs:
                if direct and depth == n - 1:
                    low, high = _LEAVES[str(leaves[zero])], _LEAVES[str(leaves[one])]
                else:
                    low, high = _select(width, zero), _select(width, one)
                part = "AA0" + _group(high) + _group(low)
                if zero == one and len(high) > 1:
                    part = "A0A0" + _group(high)
                parts.append(part)
                length += len(part) + 2
                if length >= limit:
                    break
            if length >= limit:
                break
        else:
            if not direct:
                parts += [_LEAVES[str(bit)] for bit in leaves]
                length += 5 * len(leaves)
            if length < limit:
                best = parts[0] + "".join(map(_group, parts[1:]))
                assert len(best) == length, (len(best), length)
                limit = length
    return best


def hot_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return hot(request.table)
