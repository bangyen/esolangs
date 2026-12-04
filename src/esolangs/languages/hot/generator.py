"""Hot Boolean program generator: a chain of bit readers over a table tree.

The table is a tree of Church pairs ``λs. s hi lo`` keyed by input 0 at the
root, with the combinators ``1`` and ``0`` as leaves; equal halves fold to
``K half``, and the pair ``(1, 0)`` to the identity.  The program is
``R_0 tree`` for the stages

    R_i = λt m f. f (λb a. a (a (λx. R_(i+1) (t x))))
    R_n = λt m f. f (λb a. b (λd c. d (t d c c)))

compiled to ``S``/``K`` by bracket abstraction, each holding the next as a
constant.  ``f`` is an appended ``F``, which hands ``B`` and ``A``; ``a (a
...)`` reads a marker (the next stage's ``m``) and a bit, and the tree
applied to the bits picks ``D`` or ``C`` between the opening 1 and closing 0.
Whole constants instead discard both stream bits per input with ``A0``,
then emit ``DCC`` or ``DDC``.  A symmetric table instead races a tree that
let-binds one pair per level and set count (:func:`_counted`); it wins
most profiles from n=8 and every sampled one at n=10.

Size:
    Theta(T) text worst case: 18 chars a pair and 73 a reader stage;
    n=8 majority: 1,999 chars, n=10 parity: 1,708 (14,640 as a tree).
    Constants use 4n+3 characters and rewrites; n=8 zero: 35 chars.

Decisions:
    The identity is ``0K`` (``0 K y -> y``), not ``SKK``: with the ``(1, 0)``
    fold, n=10 parity is 14,640 chars against 15,696.
"""

from collections.abc import Sequence
from math import comb

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs, symmetric_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]

_I: _Term = ("0", "K")  # 0 K y -> y

#: ``R_i`` with ``{}`` for ``R_(i+1)``.
_READ = "S(KK)(S(K(S(0K)))(S(KK)(S(KK)(S(K(S(0K)))(S(K(S(0K)))(S(KK)(S(K({})))))))))"
#: ``R_n``.
_ANSWER = (
    "S(KK)(S(K(S(0K)))(S(KK)(S(K(S(KK)))(S(K(S(0K)))(S(KK)"
    "(S(K(S(S(KS)K)))(S(S(KS)(S(KS)))(K(K(0K))))))))))"
)


def _tree(table: str, ids: Sequence[Sequence[int]], *, majority: bool = False) -> str:
    """Return the pair tree, emitting each character once from canonical IDs."""
    n = len(ids) - 1
    pieces: list[str] = []

    def emit(depth: int, slot: int, *, grouped: bool = False) -> None:
        if depth == n:
            pieces.append(table[slot])
            return
        if grouped:
            pieces.append("(")
        lo, hi = 2 * slot, 2 * slot + 1
        if (
            majority
            and depth == n - 2
            and table[4 * slot : 4 * slot + 4] in ("0001", "0111")
        ):
            # AND is lambda xy.xyx; OR is lambda xy.xxy, not searched terms.
            pieces.append("SSK" if table[4 * slot + 1] == "0" else "S(0K)(0K)")
        elif ids[depth + 1][lo] == ids[depth + 1][hi]:
            pieces.append("K")
            emit(depth + 1, lo, grouped=True)
        elif depth == n - 1 and table[lo : hi + 1] == "01":
            pieces.append("0K")
        else:
            pieces.append("S(S(0K)(K")
            emit(depth + 1, hi, grouped=True)
            pieces.append("))(K")
            emit(depth + 1, lo, grouped=True)
            pieces.append(")")
        if grouped:
            pieces.append(")")

    emit(0, 0)
    return "".join(pieces)


def hot(truth_table: str) -> str:
    """Build a Hot program printing ``truth_table[row]`` for the inputs."""
    if (
        isinstance(truth_table, str)
        and truth_table
        and truth_table.count(truth_table[0]) == len(truth_table)
    ):
        n = _validate_truth_table(truth_table)
        # A0 drops one stream bit; each input is a marker followed by its value.
        return "A0" * (2 * n) + "D" + ("D" if truth_table[0] == "1" else "C") + "C"
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    program = _ANSWER
    for _ in range(n):
        program = _READ.format(program)
    # Only the named family clears the gate ([ablations.majority_pair_rule]).
    # Majority excludes tied rows; scanning other profiles cost 0.63x on AND.
    tied_rows = comb(n, n // 2) if n % 2 == 0 else 0
    majority_ones = (len(truth_table) - tied_rows) // 2
    profile = (
        symmetric_outputs(truth_table, n)
        if truth_table.count("1") == majority_ones
        else None
    )
    majority = profile == "0" * (n // 2 + 1) + "1" * (n - n // 2)
    tree = f"{program}({_tree(truth_table, ids, majority=majority)})"
    if (outputs := counted_outputs(truth_table, n)) is not None:
        return min(tree, f"{program}({_render(_counted(outputs))})", key=len)
    return tree


def _abstract(name: str, term: _Term) -> _Term:
    """Bracket-abstract ``name`` (which must occur) with S, K and ``0K``.

    Iterative, one memo entry per distinct subterm, so deep counted levels
    neither recurse nor rescan shared subterms.
    """
    # id -> (subterm kept alive, occurs, abstraction when it occurs)
    memo: dict[int, tuple[_Term, bool, _Term]] = {}
    stack: list[tuple[_Term, bool]] = [(term, False)]
    while stack:
        current, ready = stack.pop()
        if id(current) in memo:
            continue
        if isinstance(current, str):
            memo[id(current)] = (current, current == name, _I)
            continue
        function, arg = current
        if not ready:
            stack.extend(((current, True), (arg, False), (function, False)))
            continue
        _, in_function, bare_function = memo[id(function)]
        _, in_arg, bare_arg = memo[id(arg)]
        if not in_function:
            result = function if arg == name else (("S", ("K", function)), bare_arg)
        elif not in_arg:
            result = ("S", bare_function), ("K", arg)
        else:
            result = ("S", bare_function), bare_arg
        memo[id(current)] = (current, in_function or in_arg, result)
    _, occurs, result = memo[id(term)]
    assert occurs, name
    return result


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


def _counted(outputs: str) -> _Term:
    """Let-bind one pair per level and set count instead of the table tree.

    The residual after d reads with k set is the profile slice
    ``outputs[k : k + n - d + 1]``, so equal slices are one subtree. Each
    level is an abstraction over its slices applied to their pairs, which
    name the next level's slices; one-digit slices are the leaves 1 and 0.
    """

    def ref(piece: str) -> _Term:
        return piece if len(piece) == 1 else f"<{piece}>"

    def pair(piece: str) -> _Term:
        zero, one = piece[:-1], piece[1:]
        if zero == one:
            return "K", ref(zero)
        if piece == "01":
            return _I
        return ("S", (("S", _I), ("K", ref(one)))), ("K", ref(zero))

    def children(pieces: Sequence[str]) -> list[str]:
        return list(
            dict.fromkeys(
                child
                for piece in pieces
                for child in (piece[:-1], piece[1:])
                if len(child) > 1
            )
        )

    body = pair(outputs)
    level = children([outputs])
    while level:
        for piece in reversed(level):
            body = _abstract(f"<{piece}>", body)
        for piece in level:
            body = body, pair(piece)
        level = children(level)
    return body


def hot_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return hot(request.table)
