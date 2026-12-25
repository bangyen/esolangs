"""Hot Boolean program generator: a decision tree, a list of answers or a state walk.

``AA0`` uses the input marker to select the next bit, which chooses between two
subtrees; equal halves use ``A0`` twice and keep one (:func:`_tree`).  A stored
list drops half its entries at a 0 (:func:`lookup`), or as many as the input
weighs in a sum few of whose values decide the table (:func:`_counted`).  A table
few states answer (:mod:`esolangs.generation.machine`) walks them, one row of
reading terms repeated (:func:`_walk`; n=12 two adjacent ones: 215 chars).
All programs emit the framed output after the last read.

Size:
    Worst 13, 32, 67 and 141 chars at n=1..4, then the lookup's T/2+11n+90.
    n=10 random 1847: 712 chars.
    n=8 majority: 92 chars, n=8 zero: 35 chars.
"""

from collections.abc import Sequence
from itertools import groupby

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import (
    SignedSum,
    essential_inputs,
    input_weights,
    read_at,
    signed_sums,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

_LEAVES = {"0": "DCC", "1": "DDC"}


def hot(truth_table: str) -> str:
    """Build a Hot program printing the table entry after reading all inputs."""
    n = _validate_truth_table(truth_table)
    used = essential_inputs(truth_table, n)
    weighted = input_weights(truth_table, n, essential=used)
    others = lookup(truth_table), _walk(truth_table, used)
    programs = [_tree(truth_table), *map(_counted, signed_sums(weighted))]
    return min([*programs, *(each for each in others if each)], key=len)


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


#: The Church successor ``S B``.
_SUCC = "S(S(KS)K)"


def _numeral(count: int) -> str:
    """The Church numeral ``count`` >= 1, up from ``I``."""
    return f"{_SUCC}(" * (count - 1) + "0K" + ")" * (count - 1)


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


def lookup(truth_table: str) -> str | None:
    """Print the frame, then select the indexed entry from a stored list, if any.

    ``D N STEP 0 K c`` then every entry over the essential inputs, high index
    first: the numeral N iterates :data:`_STEP` from the dropper ``K`` and the
    continuation ``c``.  An entry is a :data:`_PAIRS` code for two rows, and ``c``
    reads the last input to pick the code's reader.  Input 0's level is
    innermost, and an ignored input's is :data:`_IGNORE`.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if not kept:
        return None
    entries = read_at(truth_table, kept, n)
    pairs = (entries[at : at + 2] for at in range(len(entries) - 2, -1, -2))
    levels, last = "0", kept[-1]
    for wanted, run in groupby(range(last), kept.__contains__):
        count = len(list(run))
        steps = [f"{_numeral(count)}({_STEP})"] if wanted else [_IGNORE] * count
        for step in steps:
            levels = step + _group(levels)
    skip = "A0A0" * (n - 1 - last)
    reader = f"(AA0({skip}{_PAIR_HIGH})({skip}{_PAIR_LOW}))"
    return f"D{levels}K{reader}" + "".join(_PAIRS[pair] for pair in pairs)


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
        walk = f"{_numeral(len(list(run)))}({step if wanted else keep})({walk})"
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
