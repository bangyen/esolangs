r"""1-866-025-4037 Boolean program generator: the table's decision tree, read by ``?``.

A node is ``\`\`?AB``: the head ``?`` reads a bit and continues as ``A``
on 1, ``B`` on 0.  A leaf is ``\`0\`kk`` or ``\`1\`kk``, which prints its
bit and returns ``\`kk`` (I), a head with too few arguments, so the run
halts.  A node whose halves agree above the leaves still reads its bit, as
``\`\`W?X`` with the page's W, ``\`\`r\`\`qr\`o\`kkr``: ``W?X``
reduces to ``\`\`?XX``, whose branches both reach ``X``, written once.
A symmetric table instead races a tree that let-binds one node per level
and set count (:func:`_counted`); it wins every sampled profile from n=9.

Size:
    Theta(T) text worst case, 8 chars a row on a table with no equal
    halves; n=4 parity: 125 chars, n=10 parity: 963 chars (8,189 as a tree).

Decisions:
    The page has no S or K, so names are abstracted with Turner's B, C and
    S built from its combinators: K ``\`\`rkr``, B ``\`\`rqr``, C
    ``\`\`rrr`` and S as B(BW)(BBC), 43 chars.
"""

from collections.abc import Sequence

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]

#: Each leaf prints its bit and halts on the identity it returns.
_LEAF = {"0": "`0`kk", "1": "`1`kk"}
#: The page's W: ``W?X`` reads a bit and continues with ``X`` either way.
_SKIP = "``" + "``r``qr`o`kkr" + "?"

_I: _Term = ("k", "k")  # K' K y -> y
_B: _Term = ("r", "q"), "r"  # B x y z -> x (y z)
_C: _Term = ("r", "r"), "r"  # C x y z -> x z y
_W: _Term = ("r", (("q", "r"), ("o", _I))), "r"  # W x y -> x y y
_S: _Term = (_B, (_B, _W)), ((_B, _B), _C)  # S x y z -> x z (y z)
_LEAF_TERM: dict[str, _Term] = {"0": ("0", _I), "1": ("1", _I)}


def one_866_025_4037(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` for the input bits."""
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    parts: list[str] = []
    # A stack of nodes emitted in order: O(T).
    work: list[tuple[int, int]] = [(0, 0)]
    while work:
        depth, k = work.pop()
        if depth == n:
            parts.append(_LEAF[truth_table[k]])
            continue
        lo, hi = 2 * k, 2 * k + 1
        # The skip costs 15 chars against a second copy of at least 15.
        if depth + 1 < n and ids[depth + 1][lo] == ids[depth + 1][hi]:
            parts.append(_SKIP)
            work.append((depth + 1, lo))
        else:
            parts.append("``?")
            work += [(depth + 1, lo), (depth + 1, hi)]
    tree = "".join(parts)
    if (outputs := counted_outputs(truth_table, n)) is not None:
        return min(tree, _render(_counted(outputs)), key=len)
    return tree


def _abstract(name: str, term: _Term) -> _Term:
    """Bracket-abstract ``name`` (which must occur) with Turner's B, C and S.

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
            result = function if arg == name else ((_B, function), bare_arg)
        elif not in_arg:
            result = (_C, bare_function), arg
        else:
            result = (_S, bare_function), bare_arg
        memo[id(current)] = (current, in_function or in_arg, result)
    _, occurs, result = memo[id(term)]
    assert occurs, name
    return result


def _render(term: _Term) -> str:
    """Spell ``term`` in Unlambda syntax, a backtick before each application."""
    out: list[str] = []
    stack: list[_Term] = [term]
    while stack:
        current = stack.pop()
        if isinstance(current, str):
            out.append(current)
        else:
            out.append("`")
            stack.extend((current[1], current[0]))
    return "".join(out)


def _counted(outputs: str) -> _Term:
    """Let-bind one node per level and set count instead of the table tree.

    The residual after d reads with k set is the profile slice
    ``outputs[k : k + n - d + 1]``, so equal slices are one subtree. Each
    level is an abstraction over its slices applied to their nodes, which
    name the next level's slices; one-digit slices are the leaves.
    """

    def ref(piece: str) -> _Term:
        return _LEAF_TERM[piece] if len(piece) == 1 else f"<{piece}>"

    def node(piece: str) -> _Term:
        zero, one = piece[:-1], piece[1:]
        if zero == one and len(zero) > 1:
            return (_W, "?"), ref(zero)
        return ("?", ref(one)), ref(zero)

    def children(pieces: Sequence[str]) -> list[str]:
        return list(
            dict.fromkeys(
                child
                for piece in pieces
                for child in (piece[:-1], piece[1:])
                if len(child) > 1
            )
        )

    body = node(outputs)
    level = children([outputs])
    while level:
        for piece in reversed(level):
            body = _abstract(f"<{piece}>", body)
        for piece in level:
            body = body, node(piece)
        level = children(level)
    return body


def one_866_025_4037_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return one_866_025_4037(request.table)
