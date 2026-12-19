"""Hot Boolean program generator.

AA0 uses the input marker to select the next bit, which chooses between
two subtrees. Equal halves use A0 twice and keep one subtree. Symmetric
tables can instead store one output per set-bit count and take the tail
on input one. Every table also races :func:`_shared`, which spells each
distinct subtable once, and :func:`lookup`, which stores every entry.
All routes emit the framed output after the last read.

Size:
    Worst 13, 29, 67, 141, 197 and 234 chars at n=1..6, then the lookup's
    T+11n+89.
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
        else:
            # AA0 hi lo -> A 1 0 hi lo -> 1 bit 0 hi lo -> bit hi lo.
            pieces.append("AA0(")
            pending.extend((")", (level, lo), ")(", (level, hi)))
    return "".join(pieces)


def _profile_list(outputs: str) -> str:
    """Read into a list cursor, then frame and print its selected head."""
    n = len(outputs) - 1
    # pair b d = S (S I (K b)) (K d); the final cell only needs a head.
    cells = "".join(f"S(S(0K)(K{bit}))(K(" for bit in outputs[:-1])
    data = cells + "K" + outputs[-1] + "))" * n
    # H1 f = f data; H(i+1) f = f (Hi f). AA0 selects tail or identity.
    reader = "S(0K)(" * (n - 1) + f"S(0K)(K({data}))" + ")" * (n - 1)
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


def lookup(truth_table: str) -> str:
    """Print the frame, then select the indexed entry from a stored list.

    ``D N STEP 0 K c`` then every entry over the essential inputs, high
    index first, ``D`` for 1 and ``C`` for 0: the numeral N = n iterates
    :data:`_STEP` from the dropper ``K`` and the continuation
    ``c = λx. x C``, which prints the chosen entry and halts on ``C``
    before the entries after it run.  T+11n+89 characters with every input
    essential.  Otherwise the levels, input 0 innermost, are ``λt.`` over
    numerals of t for runs of essential inputs and :data:`_IGNORE` for
    the rest, applied to STEP.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    stored = "".join("D" if bit == "1" else "C" for bit in reversed(entries))
    if len(kept) == n:
        return f"D{_numeral(n)}({_STEP})0K(S(0K)(KC)){stored}"
    # chain = λt. levels: a run is S N rest, an ignored input S(K IGN) rest,
    # and a t-free innermost tail K(tail).
    tail, i = "0", 0
    while i < n and i not in kept:
        tail, i = _IGNORE + _group(tail), i + 1
    chain = "K" + _group(tail)
    while i < n:
        run = i
        while i < n and i in kept:
            i += 1
        if i > run:
            chain = f"S({_numeral(i - run)})({chain})"
        while i < n and i not in kept:
            chain, i = f"S(K({_IGNORE}))({chain})", i + 1
    return f"D{chain}({_STEP})K(S(0K)(KC)){stored}"


def hot(truth_table: str) -> str:
    """Build a Hot program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    best = min(_unshared(truth_table, n), lookup(truth_table), key=len)
    return _shared(truth_table, len(best)) or best


def _unshared(truth_table: str, n: int) -> str:
    """Return the constant, the tree or the profile list."""
    if (bit := constant_output(truth_table)) is not None:
        return "A0A0" * n + _LEAVES[bit]
    if n >= 4 and (outputs := counted_outputs(truth_table, n)) is not None:
        listed = _profile_list(outputs)
        # Even an endpoint test needs a growing constant sibling per tree level.
        if n >= 10:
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
