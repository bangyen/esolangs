"""Kiss Boolean program generator: the table's decision tree, read by ``S``.

A node is ``S(A)(B)``: with two arguments the head ``S`` reads a bit and
continues as ``A`` on 0, ``B`` on 1.  A leaf is ``KK``, which outputs 0 and
halts on the ``K`` left, or ``SK``, which outputs 1 and halts.  A node whose
halves agree above the leaves still reads its bit, as ``SS(SKK)X``: that
reduces to ``S X (SKK X)``, whose two branches both reach ``X``, written
once.  Output follows the last read: a constant over the last bits is the same
skip over a leaf (``S(KK)(KK)`` for one bit; printing first was 3 chars, 7
for two, shorter but wrote before the input was read). Symmetric tables race
shared levels at small arities. From eight inputs a list stores the outputs
by set count and each input one takes its tail.

Size:
    Theta(T) text worst case, 7 chars a row on a table with no equal
    halves; n=4 parity: 89 chars, n=10 parity: 293 chars (7,163 as a tree).
    The list costs 26n+74 chars; n=10 majority: 334 chars.
"""

from collections.abc import Sequence
from itertools import pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]

#: Each leaf outputs its bit and halts.
_LEAF = {"0": "KK", "1": "SK"}
_LEAF_TERM: dict[str, _Term] = {"0": ("K", "K"), "1": ("S", "K")}
#: Reads a bit and continues with the term that follows, either way.
_SKIP = "SS(SKK)"
_I: _Term = ("S", "K"), "K"  # S K K x -> x


def kiss(truth_table: str) -> str:
    """Build a Kiss program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    outputs = counted_outputs(truth_table, n)
    if n >= 8 and outputs is not None:
        listed = _profile_list(outputs)
        # Only parity and the two endpoint tests can save space by binding
        # levels here. From 17 inputs their 33 chars per interior level lose too.
        if n < 17 and len(set(pairwise(outputs))) <= 2:
            return min(listed, _render(_counted(outputs)), key=len)
        return listed
    ids = subtree_ids(truth_table)
    parts: list[str] = []
    # A stack of nodes and closing text, emitted in order: O(T).
    work: list[tuple[int, int] | str] = [(0, 0)]
    while work:
        item = work.pop()
        if isinstance(item, str):
            parts.append(item)
            continue
        depth, k = item
        if depth == n:
            parts.append(_LEAF[truth_table[k]])
            continue
        lo, hi = 2 * k, 2 * k + 1
        # The skip costs 9 chars against a second copy; a 2-char leaf is
        # cheaper written twice.
        if depth + 1 < n and ids[depth + 1][lo] == ids[depth + 1][hi]:
            parts.append(_SKIP + "(")
            work += [")", (depth + 1, lo)]
        else:
            parts.append("S(")
            work += [")", (depth + 1, hi), ")(", (depth + 1, lo)]
    tree = "".join(parts)
    if outputs is not None:
        return min(tree, _render(_counted(outputs)), key=len)
    return tree


def _abstract(name: str, term: _Term) -> _Term:
    """Bracket-abstract ``name`` (which must occur) with S, K and ``SKK``.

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
            return (("S", "S"), _I), ref(zero)
        return ("S", ref(zero)), ref(one)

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


def _profile_list(outputs: str) -> str:
    """Read once per input, advancing a Church pair only on one."""
    # pair b p = λs.s b p; the final cell only needs to answer the head request.
    data: _Term = "K", _LEAF[outputs[-1]][0]
    for bit in reversed(outputs[:-1]):
        data = ("S", (("S", _I), ("K", _LEAF[bit][0]))), ("K", data)
    # step f x = S (f x) (f (tail x)); done x = x K K prints the head.
    tail = _abstract("x", ("x", ("K", _I)))
    step = _abstract("f", _abstract("x", (("S", ("f", "x")), ("f", (tail, "x")))))
    done = _abstract("x", (("x", "K"), "K"))
    # H0 r = done; H(i+1) r = r (Hi r). Spell the step once.
    reader: _Term = "K", done
    for _ in range(len(outputs) - 1):
        reader = ("S", _I), reader
    return _render(((reader, step), data))


def kiss_request(request: GenerationRequest) -> Program:
    """Emit source through the declared generation request interface."""
    return kiss(request.table)
