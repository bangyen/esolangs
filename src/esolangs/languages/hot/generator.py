"""Hot Boolean program generator.

AA0 uses the input marker to select the next bit, which chooses between
two subtrees. Equal halves use A0 twice and keep one subtree. A bit over
two constants may instead pass itself through one drain (:func:`_split`;
first input alone: 101 to 81 chars at n=12). Symmetric
tables can instead store one output per set-bit count and take the tail
on input one. Every table also races :func:`_shared`, which spells each
distinct subtable once, and :func:`lookup`, which stores every entry.
All routes emit the framed output after the last read.

Size:
    Worst 13, 29, 67 and 141 chars at n=1..4, then the lookup's T/2+11n+98.
    n=10 random 1847: 720 chars.
    n=8 majority: 228 chars, n=8 zero: 35 chars.  The shared route pays per
    distinct subtable: on a narrow mod-3 counter 305 chars at n=8 (2,301 as
    a tree), 493 at n=12 (36,855) and 681 at n=16 (589,815).
"""

from esolangs.generation.helpers import (
    _validate_truth_table,
    subtable_levels,
    subtree_ids,
)
from esolangs.generation.lookup import constant_output, counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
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


def _profile_list(
    outputs: str, used: list[int] | None = None, total: int | None = None
) -> str:
    """Read into a list cursor, then frame and print its selected head.

    Each level of the reader reads one input; an ignored one before the last
    counted input is a level ``S(K(A0A0))``, which reads and drops a bit.
    One after it is an ``A0A0`` before each printed answer, of which one runs.
    """
    n = len(outputs) - 1
    used = list(range(n)) if used is None else used
    drop = "A0A0" * ((total or used[-1] + 1) - 1 - used[-1])
    # pair b d = S (S I (K b)) (K d); the final cell only needs a head.
    cells = "".join(f"S(S(0K)(K{bit}))(K(" for bit in outputs[:-1])
    data = cells + "K" + outputs[-1] + "))" * n
    # H1 f = f data; H(i+1) f = f (Hi f). AA0 selects tail or identity.
    reader = f"S(0K)(K({data}))"
    for i in reversed(range(used[-1])):
        reader = f"S(0K)({reader})" if i in used else f"S(K(A0A0))({reader})"
    if drop:
        return reader + f"(AA0(S(0K)(K0))(0K))K({drop}(DDC))({drop}(DCC))"
    return reader + "(AA0(S(0K)(K0))(0K))K(DDC)(DCC)"


#: ``STEP k d s = k (W d) (AA0 s (d s))`` with ``W d f = d (d f)``: from
#: ``(d, s) = (D_m, Sel)`` it builds the next level's dropper ``D_2m``
#: and selector, which reads a bit and on 0 drops the m-entry high half.
_STEP = "S(S(KS)(S(K(S(KS)))(S(K(S(KK)))(S(S(KS)K)(K(S(S(KS)K)(0K)))))))(K(S(AA0)))"
#: The Church successor ``S B``.
_SUCC = "S(S(KS)K)"


#: ``IGN k d s = k d (A0A0 s)``: an ignored input's level reads a bit and
#: keeps the dropper.
_IGNORE = "S(S(KS)(S(K(S(KS)))(S(KK))))(K(K(A0A0)))"


def _numeral(count: int) -> str:
    """The Church numeral ``count`` >= 1, ``(S B)^count 0``."""
    return f"{_SUCC}(" * (count - 1) + f"{_SUCC}0" + ")" * (count - 1)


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
    the last input to pick the code's reader: T/2+11n+98 characters.  An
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
    entries = read_at(truth_table, kept, n)
    stored = "".join(
        _PAIRS[entries[at : at + 2]] for at in range(len(entries) - 2, -1, -2)
    )
    *kept, levels = kept
    skip = "A0A0" * (n - 1 - levels)
    high, low = (
        f"{skip}({reader})" if skip else reader for reader in (_PAIR_HIGH, _PAIR_LOW)
    )
    stored = f"(AA0({high})({low})){stored}"
    if not levels:
        return f"D{stored}"
    if len(kept) == levels:
        return f"D{_numeral(levels)}({_STEP})0K{stored}"
    # chain = λt. levels: a run is S N rest, an ignored input S(K IGN) rest,
    # and a t-free innermost tail K(tail).
    tail, i = "0", 0
    while i < levels and i not in kept:
        tail, i = _IGNORE + _group(tail), i + 1
    chain = "K" + _group(tail)
    while i < levels:
        run = i
        while i < levels and i in kept:
            i += 1
        if i > run:
            chain = f"S({_numeral(i - run)})({chain})"
        while i < levels and i not in kept:
            chain, i = f"S(K({_IGNORE}))({chain})", i + 1
    return f"D{chain}({_STEP})K{stored}"


def hot(truth_table: str) -> str:
    """Build a Hot program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    best = min(_unshared(truth_table, n), lookup(truth_table), key=len)
    return _shared(truth_table, len(best)) or best


def _unshared(truth_table: str, n: int) -> str:
    """Return the constant, the tree or the profile list."""
    if (bit := constant_output(truth_table)) is not None:
        return "A0A0" * n + _LEAVES[bit]
    used = essential_inputs(truth_table, n) or [0]
    outputs = counted_outputs(read_at(truth_table, used, n), len(used))
    if n >= 4 and outputs is not None:
        listed = _profile_list(outputs, used, n)
        # Even an endpoint test needs a growing constant sibling per tree level.
        # The tree stays in the race while an input is ignored: a few
        # essential inputs make it small (49 chars against the list's 103).
        if n >= 10 and len(used) == n:
            return listed
        return min(_tree(truth_table), listed, key=len)
    return _tree(truth_table)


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
