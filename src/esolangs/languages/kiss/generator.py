"""Kiss Boolean program generator: a decision tree, a stored table or a state walk.

A node is ``S(A)(B)``: with two arguments the head ``S`` reads a bit and
continues as ``A`` on 0, ``B`` on 1.  A leaf is ``KK``, which outputs 0 and
halts on the ``K`` left, or ``SK``, which outputs 1 and halts.  Equal halves
are written once and still read their bit, as ``SS(SKK)X``: that reduces to
``S X (SKK X)``, whose two branches both reach ``X`` (:func:`_tree`).

A dense table stores its entries once (:func:`lookup`).  One that few states
answer (:mod:`esolangs.generation.machine`) repeats one reading term by a
numeral (:func:`_walk`): n=12 two adjacent ones, 4,403 -> 317 chars.

Size:
    7T-5 chars at most as a tree, T+11n+161 stored; n=4 parity: 107
    chars, n=10 parity: 231 chars, n=10 majority: 570 chars.
"""

from collections.abc import Sequence
from itertools import groupby

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]

#: Each leaf outputs its bit and halts.
_LEAF = {"0": "KK", "1": "SK"}
#: Reads a bit and continues with the term that follows, either way.
_SKIP = "SS(SKK)"
_I: _Term = ("S", "K"), "K"  # S K K x -> x
#: ``λr s. SKIP (r s)``: a level that reads its bit and keeps the state.
_PASS = f"S(K({_SKIP}))"


def kiss(truth_table: str) -> str:
    """Build a Kiss program printing ``truth_table[row]`` for the inputs."""
    _validate_truth_table(truth_table)
    walk = _walk(truth_table)
    programs = [_tree(truth_table), lookup(truth_table), *([walk] if walk else [])]
    return min(programs, key=len)


def _tree(table: str) -> str:
    """Return the tree, whose last reads are written out: shorter than a skip."""
    if len(table) == 1:
        return _LEAF[table]
    zero, one = table[: len(table) // 2], table[len(table) // 2 :]
    if len(zero) > 1 and _alike(zero, one):
        return f"{_SKIP}({_tree(zero)})"
    return f"S({_tree(zero)})({_tree(one)})"


def _alike(zero: str, one: str) -> bool:
    return zero == one


#: ``STEP k p s = k (DBL p) (p (λu. p (λv. S u v) s) s)``: from the absorber
#: ``p = P_m`` (``P_m k f x_1..x_m = k (f x_1..x_m)``) and the selector s it
#: builds ``P_2m = DBL P_m`` and the next selector, which absorbs each half
#: of its entries into a closure and reads with ``S u v``.
_STEP = (
    "S(S(KS)(S(K(S(KS)))(S(K(S(KK)))(S(S(KS)K)(K(S(S(KS)K)(SKK)))))))"
    "(K(S(S(KS)(S(S(KS)K)(S(S(KS)(S(KK)(S(KS)(S(S(KS)K)(KS)))))(KK))))(K(SKK))))"
)
#: ``IGN k p s = k p (p (λu. S u u) s)``: an ignored input reads its bit
#: and continues the same way on both.
_IGNORE = "S(S(KS)(S(K(S(KS)))(S(KK))))(K(S(SKK)(K(SS(SKK)))))"
#: The Church numerals' successor ``S B``.
_SUCC = "S(S(KS)K)"


def _numeral(count: int) -> str:
    """The Church numeral ``count`` >= 1, up from ``I``."""
    return f"{_SUCC}(" * (count - 1) + "SKK" + ")" * (count - 1)


def lookup(truth_table: str) -> str:
    """Absorb the stored entries into closures a level at a time, reading each.

    ``N STEP 0 B (λx. x K)`` then the entries over the essential inputs,
    ``S`` for 1 and ``K`` for 0: the numeral N iterates :data:`_STEP` from
    the absorber ``P_1 = B`` and the leaf selector, so the result takes all
    T entries, packs each half into a closure and reads with ``S u v`` (a
    read needs the whole expression to be ``S`` and two arguments).  The
    chosen entry prints its bit and halts on the ``K`` after it.  Input 0's
    level is innermost, and an ignored input's is :data:`_IGNORE`.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    levels = "K(SKK)"
    for wanted, run in groupby(range(n), kept.__contains__):
        count = len(list(run))
        if wanted:
            levels = f"{_numeral(count)}({_STEP})({levels})"
        else:
            levels = f"{_IGNORE}(" * count + levels + ")" * count
    entries = read_at(truth_table, kept, n).translate(str.maketrans("01", "KS"))
    return f"{levels}(S(KS)K)(S(SKK)(KK)){entries}"


def _walk(table: str) -> str | None:
    """Repeat one reading term over a state machine's states, or None past its cap.

    The state is a selector, ``λa_0 .. a_w-1. a_j``.  With the vectors
    ``A = λs. s A_0 .. A_w-1`` and ``C`` holding where each state goes on a 0 and
    a 1, ``R = λr s. S (r (A s)) (r (C s))`` reads a bit, and m inputs are
    ``N_m R`` over the answers' vector.
    """
    n = len(table).bit_length() - 1
    kept = essential_inputs(table, n)
    found = machine(read_at(table, kept, n))
    if found is None:
        return None
    width = len(found.answers)
    # A move no row makes may go anywhere.
    zero, one = (
        _vector([_select(width, to or 0) for to in half]) for half in found.moves
    )
    reader = ("S", ("K", ("S", _KS))), (_THEN, ("K", zero))
    step = ("S", (("S", _KS), reader)), (_THEN, ("K", one))
    term = _vector([_LEAF[str(int(bool(answer)))] for answer in found.answers])
    for wanted, run in groupby(reversed(range(n)), kept.__contains__):
        count = len(list(run))
        if wanted:
            term = (_numeral(count), step), term
        for _ in range(0 if wanted else count):
            term = _PASS, term
    return _render((term, _select(width, found.start)))


#: λr s. r (v s), for a vector v.
_KS: _Term = "K", "S"
_THEN: _Term = "S", (("S", _KS), "K")


def _vector(items: Sequence[_Term]) -> _Term:
    """λs. s x_1 .. x_k, spelled as bracket abstraction spells it."""
    term: _Term = ("S", _I), ("K", items[0])
    for item in items[1:]:
        term = ("S", term), ("K", item)
    return term


def _select(width: int, j: int) -> _Term:
    """λa_0 .. a_{width-1}. a_j: K once per argument skipped."""
    rest = width - 1 - j
    term: _Term = _I if rest == 0 else "K"
    for _ in range(rest - 1):
        term = ("S", ("K", "K")), term
    for _ in range(j):
        term = "K", term
    return term


def _render(term: _Term) -> str:
    """Juxtapose left-associatively, parenthesising compound arguments."""
    out: list[str] = []
    stack: list[_Term | None] = [term]
    while stack:
        current = stack.pop()
        if current is None:
            out.append(")")
        elif isinstance(current, str):
            out.append(current)
        else:
            function, arg = current
            if isinstance(arg, str) and len(arg) == 1:
                stack.append(arg)
            else:
                stack.extend((None, arg))
                stack.append("(")
            stack.append(function)
    return "".join(out)


def kiss_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return kiss(request.table)
