"""Hot Boolean program generator: a decision tree, a list of answers or a state walk.

``AA0`` uses the input marker to select the next bit, which chooses between two
subtrees; equal halves use ``A0`` twice and keep one (:func:`_tree`).  A stored
list drops half its entries at a 0, two rows an atom (:func:`lookup`), or one row
of three an atom as three readers turn (:func:`_rotated`), or as many as the
input weighs in a sum few of whose values decide the table (:func:`_counted`).
A table few states answer (:mod:`esolangs.generation.machine`) walks them, one
row of reading terms repeated (:func:`_walk`; n=12 two adjacent ones: 164 chars,
2026-12-26).
All programs emit the framed output after the last read.

Size:
    Worst 13, 32, 67 and 114 chars at n=1..4, then the lookup's T/2+11n+62 at most,
    or from n=10 the rotated rows' T/3+11n+203 at most.
    n=10 random 1847: 610 chars.
    n=8 majority: 92 chars, n=8 zero: 35 chars.
"""

from collections.abc import Sequence
from itertools import groupby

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
        programs += [lookup(truth_table, used), _walk(truth_table, used)]
    # Raced after the others, which a tie keeps.
    programs += [_rotated(truth_table, used) for used in readings(truth_table, n)]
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


#: ``ROT u a b c = u b c (K a)``: each row turns the three readers by one,
#: wrapping the one that leaves the first slot in ``K``.  The plain bracket
#: abstraction; rot.c (notes/size-round-27/hot) found no term of S, K and 0 of at
#: most 10 leaves that does it.
_ROT = "S(S(KS)(S(KK)(S(KS)(S(KS)))))(K(S(KK)(S(KK)K)))"
#: Readers of bits 0, 1 and 2 of an atom, each printing the bit and then C's 0,
#: ``A`` among the atoms: it runs after the end marker is read, where the stream
#: is 0s.  Frozen from a bounded search, rd.c (notes/size-round-27/hot,
#: ``./rd 46 1``): ``λx. x L_1 .. L_k`` over arguments of one atom or a pair, text
#: at most 46 each.
_ROW_READERS = (
    "S(S(S(0K)(KS))(K(CC)))(K(DC))",
    "S(S(S(S(0K)(K(KA)))(KB))(KS))(K(CB))",
    "S(S(S(S(0K)(KS))(K0))(K(CC)))(K(DC))",
)
#: The atom holding rows 3q, 3q+1 and 3q+2 of the stored list, for those readers.
_ROW_ATOMS = {
    "100": "K",
    "110": "S",
    "010": "F",
    "001": "A",
    "101": "B",
    "011": "0",
    "000": "C",
    "111": "D",
}
#: ``λa b. a``: the first reader slot.
_FIRST_SLOT = "S(KK)K"


def lookup(truth_table: str, kept: list[int]) -> str | None:
    """Print the frame, then select the indexed entry from a stored list, if any.

    ``D N STEP (K c) K`` then the :data:`_PAIRS` code of every pair of rows over
    the ``kept`` inputs: the numeral N iterates :data:`_STEP` onto the
    continuation ``c``, and the first dropper ``K`` takes a pair.  ``c`` reads the
    last input to pick a reader.  Input 0's level is outermost and drops one
    pair, so they come in the order of their bits reversed, high first; an
    ignored input's is :data:`_IGNORE`.
    """
    n = _validate_truth_table(truth_table)
    if not kept:
        return None
    entries = read_at(truth_table, kept, n)
    skip = "A0A0" * (n - 1 - kept[-1])
    reader = f"AA0({skip}{_PAIR_HIGH})({skip}{_PAIR_LOW})"
    width = len(kept) - 1
    pairs = (2 * int(f"{at:0{width}b}"[::-1], 2) for at in reversed(range(1 << width)))
    return f"D{_levels(kept, kept[-1], f'K({reader})')}K" + "".join(
        _PAIRS[entries[at : at + 2]] for at in pairs
    )


def _rotated(truth_table: str, kept: list[int]) -> str | None:
    """Store three rows an atom, all eight atoms used, and turn three readers.

    ``D N STEP y ROT R_0 R_1 R_2`` then the atoms: a level over every ``kept``
    input, the last one too, drops one row on a 0 and the readers turn by one
    with it (:data:`_ROT`), so after R rows the first slot holds
    ``K^(R//3) R_(R%3)``, each ``K`` dropping an atom before the one with row R.
    ``y = K(A0 .. S(KK)K)`` reads the end marker and keeps the first slot, so
    every row reads one bit past its input, and ``A`` runs only after that.
    """
    n = _validate_truth_table(truth_table)
    if not kept:
        return None
    entries = read_at(truth_table, kept, n)
    count = 1 << len(kept)
    stored = [
        entries[int(f"{count - 1 - row:0{len(kept)}b}"[::-1], 2)]
        for row in range(count)
    ]
    stored += ["0"] * (-count % 3)
    atoms = "".join(
        _ROW_ATOMS["".join(stored[at : at + 3])] for at in range(0, len(stored), 3)
    )
    trail = "A0A0" * (n - 1 - kept[-1])
    levels = _levels(kept, kept[-1] + 1, f"K(A0{trail}({_FIRST_SLOT}))")
    readers = "".join(f"({reader})" for reader in _ROW_READERS)
    return f"D{levels}({_ROT}){readers}{atoms}"


def _levels(kept: list[int], below: int, levels: str) -> str:
    """Wrap ``levels`` in one :data:`_STEP` level a kept input below ``below``.

    Runs of kept inputs share a numeral; an ignored input's level is :data:`_IGNORE`.
    """
    for wanted, run in groupby(reversed(range(below)), kept.__contains__):
        count = len(list(run))
        steps = [f"{numeral(count, '0K')}({_STEP})"] if wanted else [_IGNORE] * count
        for step in steps:
            levels = f"{step}({levels})"
    return levels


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
