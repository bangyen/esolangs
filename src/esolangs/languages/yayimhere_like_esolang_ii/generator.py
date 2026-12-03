"""Build a lazy decision tree using positive Church numerals.

The input digit compares against Church 1 by swapping two continuations.
The selected continuation carries its sibling and the preceding unused
arguments forward. Each leaf emits one digit and places those arguments
and the remaining input beyond Church 257. The leaf numerals are
spelled closed-form: a numeral m applied to n is n^m, so 257 is
succ(16^2), 49 is 7^2 and 50 is 2*5^2. Every node emits fixed-size
syntax, so both construction time and output size are linear in T.

Size:
    69 chars per node, 34 per skip, 497 per crossed pair, 331 or 289 per
    leaf; at most 2708*2^(n-3) - 67 from n=3. n=4 parity: 3,393 chars.
"""

from esolangs.generation.helpers import subtree_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]


def _app(first: _Term, *rest: _Term) -> _Term:
    for arg in rest:
        first = first, arg
    return first


def _has(term: _Term, name: str) -> bool:
    return term == name if isinstance(term, str) else any(_has(t, name) for t in term)


def _abstract(name: str, term: _Term) -> _Term:
    if term == name:
        return "i"
    assert not isinstance(term, str)
    function, arg = term
    if not _has(function, name):
        if arg == name:
            return function
        return _app(_B, function, _abstract(name, arg))
    if not _has(arg, name):
        return _app(_C, _abstract(name, function), arg)
    return _app(_S, _abstract(name, function), _abstract(name, arg))


def _lambda(term: _Term, *names: str) -> _Term:
    for name in reversed(names):
        term = _abstract(name, term)
    return term


def _tokens(term: _Term) -> list[str]:
    if isinstance(term, str):
        return [term]
    return ["^", *_tokens(term[0]), *_tokens(term[1])]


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


def _leaf(bit: int) -> str:
    output = _app(_PAIR, _DIGITS[bit], _app(_PAIR, _STOP, _app("stream", "junk")))
    return "".join(_tokens(_lambda(output, "junk", "stream")))


_BEFORE, _BETWEEN, _AFTER = (
    "".join(_tokens(_node("L", "R"))).replace("L", " ").replace("R", " ").split(" ")
)
_LEAVES = _leaf(0), _leaf(1)


def _skip() -> tuple[str, str]:
    callback = _lambda(_app("L", _app("ch", "junk"), "tail"), "ch", "tail")
    before, after = "".join(
        _tokens(_lambda(_app("stream", callback), "junk", "stream"))
    ).split("L")
    return before, after


_SKIP_BEFORE, _SKIP_AFTER = _skip()
_CROSSED = "^^" + "".join(
    _tokens(_lambda(_node(_node("l", "r"), _node("r", "l")), "l", "r"))
)


def yayimhere_like_esolang_ii(truth_table: str) -> str:
    """Return a program that prints the selected Boolean digit."""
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
