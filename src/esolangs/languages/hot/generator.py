"""Hot Boolean program generator: a decision tree, a list of answers or a state walk.

``AA0`` uses the input marker to select the next bit, which chooses between two
subtrees; equal halves use ``A0`` twice and keep one (:func:`_tree`).  A stored
list, two rows an atom or eight in some three (:func:`_triple`), drops half its
entries at a 0 (:func:`lookup`), or as many as the input weighs in a sum few of
whose values decide the table (:func:`_counted`).  A table few states answer
(:mod:`esolangs.generation.machine`) walks them, one row of reading terms repeated
(:func:`_walk`; n=12 two adjacent ones: 164 chars, 2026-12-26).
All programs emit the framed output after the last read.

Size:
    Worst 13, 32, 67 and 114 chars at n=1..4, then the lookup's T/2+11n+62 at most,
    or from n=13 some 0.41T+11n+430.
    n=10 random 1847: 633 chars.
    n=8 majority: 92 chars, n=8 zero: 35 chars.
"""

from collections.abc import Sequence
from itertools import groupby, pairwise

from esolangs.generation.church import numeral
from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    input_weights,
    read_at,
    readings,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_LEAVES = {"0": "DCC", "1": "DDC"}


def hot(truth_table: str) -> str:
    """Build a Hot program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    programs: list[str | None] = [_tree(truth_table)]
    for used in readings(truth_table, n):
        weighted = input_weights(truth_table, n, essential=used)
        programs += map(_counted, signed_sums(weighted))
        programs += [lookup(truth_table, used, rows) for rows in _BLOCKS]
        programs.append(_walk(truth_table, used))
    return min(filter(None, programs), key=len)


def _tree(table: str) -> str:
    if len(table) == 1:
        return _LEAVES[table]
    zero, one = table[: len(table) // 2], table[len(table) // 2 :]
    if _alike(zero, one):
        return "A0A0" + _tree(zero)
    # AA0 hi lo -> A 1 0 hi lo -> 1 bit 0 hi lo -> bit hi lo.
    return f"AA0({_tree(one)})({_tree(zero)})"


def _alike(zero: str, one: str) -> bool:
    return zero == one


def _dropper(weight: int) -> str:
    """``d s x_1 .. x_weight = s``: ``S (K K)`` adds a dropped argument."""
    return "S(KK)(" * (weight - 1) + "K" + ")" * (weight - 1)


def _counted(classed: SignedSum) -> str:
    """Drop each 0's weight from a flat list of the outputs, highest first.

    A read is ``S(AA0) d s``: the bit picks ``s`` on 1 and ``d s``, which
    drops its weight's entries, on 0.  The entry left is a :data:`_PAIRS` code.
    """
    text = _PAIR_HIGH
    for weight in reversed(classed.weights):
        dropper = _group(_dropper(abs(weight)))
        # λs. AA0 (d s) s drops at a 1 instead.
        step = f"S(S(K(AA0)){dropper})(0K)" if weight < 0 else f"S(AA0){dropper}"
        text = f"{step if weight else 'A0A0'}({text})"
    stored = "".join(_PAIRS[bit * 2] for bit in reversed(classed.outputs))
    return f"D{text}{stored}"


#: ``STEP y d = AA0 u (d u)`` with ``u = y (S B I d)``: reads a bit, which on 0
#: drops what ``d`` does, and goes on with a dropper of twice as many.
_STEP = "S(K(S(S(AA0))))(S(S(KS)K)(K(S(S(KS)K)(0K))))"
#: ``IGN y d = A0A0 (y d)``: an ignored input's level reads a bit and keeps the
#: dropper.
_IGNORE = "S(K(A0A0))"

#: The two answers of a pair, at last input 0 then 1, as one combinator.
_PAIRS = {"00": "C", "01": "B", "10": "0", "11": "D"}
#: Readers for input 1 and 0: each applied to a :data:`_PAIRS` code prints its
#: answer and halts whatever entries follow.  The shortest with one atom a
#: code, by exhaustive search over terms of six atoms.
_PAIR_HIGH = "S(SS(CB))0"
_PAIR_LOW = "S(S(KB))(CC)"


#: Rows a stored block may hold, all raced.
_BLOCKS = (2, 8)
#: Readers of three-bit atoms, each printing one bit of its atom, then a 0; none
#: runs ``A``, which would read past the input.  Every list of up to six
#: arguments of one or two atoms to hand the atom was tried, and lists where one
#: argument hands it a second list.  ``Z`` marks where the first, given ``K``, goes
#: on with the entries that follow.
_FIRST = "S(S(S(S(S(0K)(KS))(K(S0)))(KK))(K(CC)))(KZ)"
_LAST = "S(S(S(S(S(S(0K)(K(K0)))(KK))(K0))(K(CC)))(K(DC)))(S(S(0K)(K(CC)))(K(DC)))"
_READERS = (_FIRST, "S(S(S(S(S(S(0K)(KS))(K(KS)))(K0))(KB))(K(CC)))(KK)", _LAST)
_FLAGGED_READERS = (
    "S(S(S(S(0K)(KK))(KK))(K(CC)))(K(FC))",
    _LAST,
    "S(S(S(S(0K)(KK))(K(KC)))(K(DC)))(KC)",
)
#: The codes for those readers.  ``K`` is 001 or 101, by the flag of its block,
#: and the group the other; so is the group the one code the flagged atom lacks.
_ATOMS = {"000": "C", "111": "D", "010": "S", "100": "F", "110": "B", "011": "0"}
_ATOMS |= {"001": "(K0)", "101": "(SB)"}
_FLAGGED = {"000": "C", "111": "D", "011": "K", "001": "S", "100": "F", "101": "B"}
_FLAGGED |= {"010": "0", "110": "(SB)"}
#: ``λr. AA0 (K r) r``: a 1 drops an entry before the reader.
_SECOND = "S(S(K(AA0))K)(0K)"


def _triple(rows: str) -> str:
    """Return eight rows as three entries, by the flag that takes fewer characters.

    Rows 0, 2 and 4 are the first's bits, 1, 3 and 5 the second's, and the
    third holds 6, 7 and the flag.
    """
    return min(
        (
            "".join({**_ATOMS, f"{flag}01": "K"}[rows[at:6:2]] for at in (0, 1))
            + _FLAGGED[rows[6:] + flag]
            for flag in "01"
        ),
        key=len,
    )


def _pair_reader(skips: Sequence[str]) -> str:
    """Return the reader of the last input and a pair."""
    return f"AA0({skips[-1]}{_PAIR_HIGH})({skips[-1]}{_PAIR_LOW})"


def _triple_reader(skips: Sequence[str]) -> str:
    """Return the reader of the last three inputs and three entries."""
    middle, low, end = skips
    first, *others = _READERS
    flag = _FLAGGED_READERS[2]
    # Row 1's reader starts at the second entry, so the third is next.
    zero, one = (first.replace("Z", _group(to)) for to in (f"K({flag})", flag))
    leaves = [f"AA0({end}K({one}))({end}{zero})"]
    leaves += [f"{_SECOND}({end}{reader})" for reader in others]
    low_row, high_row = _FLAGGED_READERS[:2]
    leaves.append(f"K(K(AA0({end}{high_row})({end}{low_row})))")
    ones, zeros = (
        f"({middle}AA0({low}{leaves[at + 1]})({low}{leaves[at]}))" for at in (2, 0)
    )
    return f"AA0{ones}{zeros}"


def lookup(truth_table: str, kept: list[int], rows: int = 2) -> str | None:
    """Print the frame, then select the indexed entry from a stored list, if any.

    ``D N STEP (K c) d`` then every block over the ``kept`` inputs: the numeral
    N iterates :data:`_STEP` onto the continuation ``c``, and the first dropper
    ``d`` takes a block.  That is a :data:`_PAIRS` code for two rows or three
    entries for eight (:func:`_triple`), and ``c`` reads the last inputs to pick a
    reader.  Input 0's level is outermost and drops one block, so they come in the
    order of their bits reversed, high first; an ignored input's is
    :data:`_IGNORE`.
    """
    n = _validate_truth_table(truth_table)
    if 1 << len(kept) < rows:
        return None
    entries = read_at(truth_table, kept, n)
    inner = kept[1 - rows.bit_length() :]
    skips = ["A0A0" * (to - at - 1) for at, to in pairwise([*inner, n])]
    pairs = rows == 2
    levels = f"K({_pair_reader(skips) if pairs else _triple_reader(skips)})"
    for wanted, run in groupby(reversed(range(inner[0])), kept.__contains__):
        count = len(list(run))
        steps = [f"{numeral(count, '0K')}({_STEP})"] if wanted else [_IGNORE] * count
        for step in steps:
            levels = f"{step}({levels})"
    width = len(kept) - len(inner)
    blocks = (
        rows * int(f"{at:0{width}b}"[::-1], 2) for at in reversed(range(1 << width))
    )
    block = _PAIRS.__getitem__ if pairs else _triple
    return f"D{levels}{_group(_dropper(1 if pairs else 3))}" + "".join(
        block(entries[at : at + rows]) for at in blocks
    )


def _walk(table: str, used: list[int]) -> str | None:
    """Return the walk over a state machine of the ``used`` inputs, if any.

    State ``j`` of ``k`` is the selector ``λa_1 .. a_k. a_j``, and ``T_j`` is
    ``AA0 h l``: it reads an input and leaves ``h`` or ``l``, the state a 1 or a 0
    goes to.  So ``STEP x = x T_1 .. T_k`` takes a state to the next, and
    ``N STEP start D_1 .. D_k`` prints the answer of the state left.  The head
    reduces the innermost step first, which reads the first input.  An ignored
    input's ``T_j`` is ``A0A0`` and the state.
    """
    n = len(table).bit_length() - 1
    found = machine(read_at(table, used, n))
    if found is None:
        return None
    width = len(found.answers)
    states = [_select(width, j) for j in range(width)]
    # A move no row makes may go anywhere.
    low, high = ([states[to or 0] for to in half] for half in found.moves)
    step = _step([f"AA0({one})({zero})" for one, zero in zip(high, low, strict=True)])
    keep = _step([f"A0A0({state})" for state in states])
    walk = states[found.start]
    for wanted, run in groupby(range(n), used.__contains__):
        walk = f"{numeral(len(list(run)), '0K')}({step if wanted else keep})({walk})"
    return walk + "".join(f"({_LEAVES[str(int(bool(a)))]})" for a in found.answers)


def _step(terms: Sequence[str]) -> str:
    """Return ``λx. x T_1 .. T_k``."""
    return "S(" * len(terms) + "0K" + "".join(f")(K({term}))" for term in terms)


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
        return "0K" if j == 0 else _wrap("0", j - 1)
    # S(KK)c a = K (c a): one more argument dropped after a_j.
    core = "K" if rest == 1 else "S(KK)(" * (rest - 2) + "S(KK)K" + ")" * (rest - 2)
    return _wrap(core, j)


def _group(term: str) -> str:
    return term if len(term) == 1 else f"({term})"


def hot_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return hot(request.table)
