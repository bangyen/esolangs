"""Build a lazy decision tree using positive Church numerals.

The input digit compares against Church 1 by swapping two continuations.
The selected continuation carries its sibling and the preceding unused
arguments forward. Each leaf emits one digit and places those arguments
and the remaining input beyond Church 257. The leaf numerals are
spelled closed-form: a numeral m applied to n is n^m, so 257 is
succ(16^2), 49 is 7^2 and 50 is 2*5^2. Every node emits fixed-size
syntax, so both construction time and output size are linear in T.
A symmetric table instead let-binds one node per level and set count
(:func:`_counted`), O(n^3) characters, smaller from two inputs.

Size:
    69 chars per node, 34 per skip, 497 per crossed pair, 331 or 289 per
    leaf; at most 2708*2^(n-3) - 67 from n=3. n=4 parity: 1,819 chars.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]


def _app(first: _Term, *rest: _Term) -> _Term:
    for arg in rest:
        first = first, arg
    return first


def _abstract(name: str, term: _Term) -> _Term:
    """Bracket-abstract ``name`` (which must occur) with B, C, S and I.

    Iterative, one memo entry per distinct subterm, so deep counted
    levels neither recurse nor rescan shared subterms.
    """
    # id -> (subterm kept alive, occurs, abstraction when it occurs)
    memo: dict[int, tuple[_Term, bool, _Term]] = {}
    stack: list[tuple[_Term, bool]] = [(term, False)]
    while stack:
        current, ready = stack.pop()
        if id(current) in memo:
            continue
        if isinstance(current, str):
            memo[id(current)] = (current, current == name, "i")
            continue
        function, arg = current
        if not ready:
            stack.extend(((current, True), (arg, False), (function, False)))
            continue
        _, in_function, bare_function = memo[id(function)]
        _, in_arg, bare_arg = memo[id(arg)]
        if not in_function:
            result = function if arg == name else _app(_B, function, bare_arg)
        elif not in_arg:
            result = _app(_C, bare_function, arg)
        else:
            result = _app(_S, bare_function, bare_arg)
        memo[id(current)] = (current, in_function or in_arg, result)
    _, occurs, result = memo[id(term)]
    assert occurs, name
    return result


def _lambda(term: _Term, *names: str) -> _Term:
    for name in reversed(names):
        term = _abstract(name, term)
    return term


def _tokens(term: _Term) -> list[str]:
    """Prefix ``^`` application, iteratively for deep counted terms."""
    tokens: list[str] = []
    stack = [term]
    while stack:
        current = stack.pop()
        if isinstance(current, str):
            tokens.append(current)
        else:
            tokens.append("^")
            stack.extend((current[1], current[0]))
    return tokens


_B = "^^hei"
_C = "^^rrr"
_T = "^^^rrri"
_W = "^^r^hrr"
# W supplies the second occurrence of x in f x (g x).
_DISTRIBUTE = _lambda(_app("f", "x", _app("g", "z")), "f", "g", "x", "z")
_S = _lambda(_app(_W, _app(_DISTRIBUTE, "f", "g")), "f", "g")
_PAIR = _lambda(_app("z", "x", "y"), "x", "y", "z")
_SUCC = _lambda(_app("f", _app("n", "f", "x")), "n", "f", "x")
_TWO = _app(_W, _B)
_DOUBLE = _app(_C, _B, _TWO)


# Closed-form spellings: a numeral m n is n^m, so 2^2 = 4, 4^2 = 16, 16^2 = 256.
_FOUR = _app(_TWO, _TWO)
_STOP = _app(_SUCC, _app(_TWO, _app(_TWO, _FOUR)))  # 257
_FIVE = _app(_SUCC, _FOUR)
_DIGITS = (
    _app(_TWO, _app(_SUCC, _app(_DOUBLE, _app(_SUCC, _TWO)))),  # 7^2 = 49
    _app(_B, _TWO, _app(_TWO, _FIVE)),  # 2 * 5^2 = 50
)


def _branch(child: _Term) -> _Term:
    return _lambda(_app(child, _app("unused", "prior")), "unused", "prior")


def _node(left: _Term, right: _Term) -> _Term:
    callback = _lambda(
        _app("ch", _T, _branch(left), _app(_T, _branch(right)), "junk", "tail"),
        "ch",
        "tail",
    )
    return _lambda(_app("stream", callback), "junk", "stream")


def _leaf(bit: int) -> _Term:
    output = _app(_PAIR, _DIGITS[bit], _app(_PAIR, _STOP, _app("stream", "junk")))
    return _lambda(output, "junk", "stream")


_BEFORE, _BETWEEN, _AFTER = (
    "".join(_tokens(_node("L", "R"))).replace("L", " ").replace("R", " ").split(" ")
)
_LEAF_TERMS = _leaf(0), _leaf(1)
_LEAVES = tuple("".join(_tokens(leaf)) for leaf in _LEAF_TERMS)


def _skip(child: _Term) -> _Term:
    callback = _lambda(_app(child, _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "junk", "stream")


_SKIP_BEFORE, _SKIP_AFTER = "".join(_tokens(_skip("L"))).split("L")


def _counted(outputs: str) -> str:
    """Share one node per (level, set count): at most n + 1 per level.

    A symmetric table's residual after d reads with k set is the profile
    slice ``outputs[k : k + n - d + 1]``, so equal slices are one subtree.
    Each level is let-bound, an abstraction over its slices applied to
    their nodes, which name the next level's slices.  Bracket abstraction
    over at most n + 1 names keeps a level O(n^2) and the program O(n^3);
    over a random table's wide levels it grows past the tree from n = 9.
    """
    n = len(outputs) - 1

    def name(piece: str) -> str:
        return f"v{len(piece)}_{piece}"

    def node(piece: str) -> _Term:
        zero, one = piece[:-1], piece[1:]
        return _skip(name(zero)) if zero == one else _node(name(zero), name(one))

    def children(piece: str) -> tuple[str, ...]:
        zero, one = piece[:-1], piece[1:]
        return (zero,) if zero == one else (zero, one)

    body = node(outputs)
    level = dict.fromkeys(children(outputs))
    for _ in range(n):
        pieces = list(level)
        if len(pieces[0]) == 1:
            values = [_LEAF_TERMS[int(piece)] for piece in pieces]
            following: dict[str, None] = {}
        else:
            values = [node(piece) for piece in pieces]
            following = dict.fromkeys(c for piece in pieces for c in children(piece))
        body = _app(_lambda(body, *map(name, pieces)), *values)
        level = following
        if not level:
            break
    return "".join(_tokens(_app(body, "i")))


_CROSSED = "^^" + "".join(
    _tokens(_lambda(_node(_node("l", "r"), _node("r", "l")), "l", "r"))
)


def yayimhere_like_esolang_ii(truth_table: str) -> str:
    """Return a program that prints the selected Boolean digit."""
    tree = _tree(truth_table)
    n = len(truth_table).bit_length() - 1
    if (outputs := counted_outputs(truth_table, n)) is not None:
        return min(tree, _counted(outputs), key=len)
    return tree


def _tree(truth_table: str) -> str:
    """The lazy decision tree, sharing only crossed blocks."""
    ids = subtree_ids(truth_table)
    fragments = ["^"]
    pending: list[str | tuple[int, int]] = [(0, 0)]
    while pending:
        task = pending.pop()
        if isinstance(task, str):
            fragments.append(task)
            continue
        depth, index = task
        node = ids[depth][index]
        if depth == len(ids) - 1:
            fragments.append(_LEAVES[node])
            continue
        child = index * 2
        zero, one = ids[depth + 1][child : child + 2]
        if zero == one:
            fragments.append(_SKIP_BEFORE)
            pending.extend((_SKIP_AFTER, (depth + 1, child)))
        elif depth + 2 < len(ids) and _crossed(ids[depth + 2], child * 2):
            fragments.append(_CROSSED)
            pending.extend(((depth + 2, child * 2 + 1), (depth + 2, child * 2)))
        else:
            fragments.append(_BEFORE)
            pending.extend(
                (_AFTER, (depth + 1, child + 1), _BETWEEN, (depth + 1, child))
            )
    fragments.append("i")
    return "".join(fragments)


def _crossed(children: tuple[int, ...], start: int) -> bool:
    """Share crossed blocks that have at least one nonconstant child."""
    a, b, c, d = children[start : start + 4]
    return a == d and b == c and max(a, b) >= 2


def yayimhere_like_esolang_ii_request(request: GenerationRequest) -> Program:
    """Emit one selector through the Boolean backend."""
    return yayimhere_like_esolang_ii(request.table)
