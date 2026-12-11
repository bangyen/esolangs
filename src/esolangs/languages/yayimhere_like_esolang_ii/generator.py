"""Build a lazy decision tree using positive Church numerals.

The input digit compares against Church 1 by swapping two continuations.
The selected continuation carries its sibling and the preceding unused
arguments forward. Each leaf emits one digit and places those arguments
and the remaining input beyond Church 257. The leaf numerals are
spelled closed-form: a numeral m applied to n is n^m, so 257 is
succ(16^2), 49 is 7^2 and 50 is 2*5^2. Every node emits fixed-size
syntax, so both construction time and output size are linear in T.
From three inputs an asymmetric tree also prices a shared output emitter
([ablations.shared_output_numerals]). A nonconstant symmetric table from
two inputs walks an R-pair list in
set-count order, carrying discarded arguments unevaluated.
Either races a pair tree, the table as pairs ``r L (r R)`` over leaves
i and r, which one picker applied Church-n times halves per input
([ablations.pair_tree]); a skip reads each run of ignored inputs where
that is shorter. The shortest ships.

Size:
    69 chars per node, 34 per skip, 497 per crossed pair, 331 or 289 per
    unshared leaf. A shared leaf costs 27 chars with a 668-char wrapper.
    The pair tree is 6T+26bl(n)+50bit_count(n)+1003 chars.
    n=4 parity: 1,009 chars; n=8 random 1847: 2,693 chars;
    n=12 random 1847: 25,783 chars.
"""

from itertools import groupby

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import essential_inputs, read_at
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


def _shared_output() -> _Term:
    """Select the output arm once, behind any pending input selectors."""
    unused = _app("unused", "junk")
    zero = _lambda(_app(_LEAF_TERMS[0], unused, "stream"), "unused", "junk", "stream")
    one = _lambda(_app(_LEAF_TERMS[1], unused, "stream"), "junk", "unused", "stream")
    return _lambda(_app("bit", zero, one, "junk", "stream"), "bit", "junk", "stream")


_SHARED_LEAVES = tuple(
    "".join(
        _tokens(_lambda(_app("emit", bit, "junk", "stream"), "junk", "stream", "emit"))
    )
    for bit in ("i", "r")
)
# C applies the chosen tree to its input before supplying the shared emitter.
_SHARED_PREFIX = "^^" + _C
_SHARED_OUTPUT = "".join(_tokens(_shared_output()))


def _skip(child: _Term) -> _Term:
    callback = _lambda(_app(child, _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "junk", "stream")


_SKIP_BEFORE, _SKIP_AFTER = "".join(_tokens(_skip("L"))).split("L")


def _list_step() -> _Term:
    """Read one digit, taking the tail on one and preserving the unused branch."""
    zero = _lambda(
        _app("f", "data", _app("unused", "junk")), "unused", "f", "data", "junk"
    )
    take = _lambda(
        _app("f", "tail", _app("bit", _app("unused", "junk"))),
        "bit",
        "tail",
        "unused",
        "f",
        "junk",
    )
    one = _lambda(_app("data", take, "unused", "f"), "unused", "f", "data")
    # Church 1 and 2 use T to put zero or one first. The selected arm
    # receives its sibling, continuation, cursor, junk, and input tail.
    callback = _lambda(_app("ch", _T, zero, _app(_T, one), "f", "data", "junk"), "ch")
    return _lambda(_app("stream", callback), "f", "data", "junk", "stream")


def _list_done() -> _Term:
    """Select the leaf with i or r, putting its sibling and tail in the junk."""
    arms = [
        _lambda(_app(leaf, _app("unused", "tail", "junk")), "unused", "tail", "junk")
        for leaf in _LEAF_TERMS
    ]
    return _app(_T, _lambda(_app("bit", *arms), "bit"))


_LIST_STEP = _list_step()
_LIST_DONE = _list_done()
_ITERATE = _app(_B, _W, _app(_C, _B))  # O h f = f (h f)


def _profile_list(outputs: str) -> str:
    """Read the whole input, then print the head of the remaining list."""
    data: _Term = "i"
    for bit in reversed(outputs):
        # r b (r d) s = s b d; i selects the first output arm, r the second.
        data = _app("r", "i" if bit == "0" else "r", _app("r", data))
    reader = _app(_T, _LIST_DONE)
    for _ in range(len(outputs) - 2):
        reader = _app(_ITERATE, reader)
    return "".join(_tokens(_app(reader, _LIST_STEP, data, "i")))


_CROSSED = "^^" + "".join(
    _tokens(_lambda(_node(_node("l", "r"), _node("r", "l")), "l", "r"))
)


def _pick() -> _Term:
    """One input picks a half of a pair ``r L (r R)``; the other joins junk."""
    arms = (
        _lambda(
            _app(
                "data",
                _lambda(
                    _app("next", keep, _app("unused", _app(drop, "junk")), "tail"),
                    "a",
                    "b",
                ),
            ),
            "unused",
            "next",
            "data",
            "junk",
            "tail",
        )
        for keep, drop in (("a", "b"), ("b", "a"))
    )
    zero, one = arms
    callback = _lambda(
        _app("ch", _T, zero, _app(_T, one), "next", "data", "junk"), "ch"
    )
    return _lambda(_app("stream", callback), "next", "data", "junk", "stream")


def _pick_done() -> _Term:
    """A leaf i or r selects its output arm: r a0 a1 j s = a1 j a0 s."""
    arm0, arm1 = (
        _lambda(_app(leaf, _app("other", "x"), "stream"), "other", "x", "stream")
        for leaf in _LEAF_TERMS
    )
    return _lambda(_app("bit", arm0, arm1, "junk", "tail"), "bit", "junk", "tail")


def _skip_input() -> _Term:
    """Read an ignored input into junk and keep the whole pair tree."""
    callback = _lambda(_app("next", "data", _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "next", "data", "junk", "stream")


_PICK_TERM, _SKIP_TERM = _pick(), _skip_input()
_PICK = "".join(_tokens(_PICK_TERM))
_PICK_SKIP = "".join(_tokens(_SKIP_TERM))
_PICK_DONE = "".join(_tokens(_pick_done()))


def _church(k: int) -> _Term:
    """Church k from i, doubling per bit and adding its ones."""
    count: _Term = "i"
    for bit in bin(k)[3:]:
        count = _app(_DOUBLE, count)
        if bit == "1":
            count = _app(_SUCC, count)
    return count


def _pairs(truth_table: str, n: int, *, fold: bool = False) -> str:
    """Church counts apply the picker to a balanced pair tree of the table.

    Folded, the tree holds the essential inputs only and a skip reads each
    run of ignored ones; that costs more than it saves at small T.
    """
    essential = essential_inputs(truth_table, n) if fold else list(range(n))
    table = read_at(truth_table, essential, n) if essential else truth_table[0]
    kept = set(essential)
    runs = [(used, len(list(g))) for used, g in groupby(i in kept for i in range(n))]
    if sum(used for used, _ in runs) > 1:
        # Bind the picker once: abstracting it costs less than a second copy.
        chain: _Term = "done"
        for used, run in reversed(runs):
            chain = _app(_church(run), "pick" if used else _SKIP_TERM, chain)
        text = "".join(_tokens(_app(_lambda(chain, "pick"), _PICK_TERM)))
        tokens = ["^^", text.replace("done", _PICK_DONE)]
    else:
        text = _PICK_DONE
        for used, run in reversed(runs):
            text = (
                "^^"
                + "".join(_tokens(_church(run)))
                + (_PICK if used else _PICK_SKIP)
                + text
            )
        tokens = ["^^", text]
    pending: list[str | tuple[int, int]] = [(0, len(table))]
    while pending:
        task = pending.pop()
        if isinstance(task, str):
            tokens.append(task)
            continue
        start, stop = task
        if stop - start == 1:
            tokens.append("ir"[int(table[start])])
            continue
        middle = (start + stop) // 2
        tokens.append("^^r")
        pending.extend(((middle, stop), "^r", (start, middle)))
    tokens.append("i")
    return "".join(tokens)


def yayimhere_like_esolang_ii(truth_table: str) -> str:
    """Return a program that prints the selected Boolean digit."""
    n = _validate_truth_table(truth_table)
    if n >= 2 and (outputs := counted_outputs(truth_table, n)) is not None:
        selector = _profile_list(outputs)
    else:
        selector = _tree(truth_table, share_output=n >= 3)
    pairs = _pairs(truth_table, n), _pairs(truth_table, n, fold=True)
    return min(selector, *pairs, key=len)


def _tree(truth_table: str, *, share_output: bool = False) -> str:
    """The lazy decision tree, sharing only crossed blocks."""
    ids = subtree_ids(truth_table)
    fragments: list[str | int] = ["^"]
    saving = 0
    pending: list[str | tuple[int, int]] = [(0, 0)]
    while pending:
        task = pending.pop()
        if isinstance(task, str):
            fragments.append(task)
            continue
        depth, index = task
        node = ids[depth][index]
        if depth == len(ids) - 1:
            fragments.append(node)
            saving += len(_LEAVES[node]) - len(_SHARED_LEAVES[node])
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
    if share_output and saving > len(_SHARED_PREFIX) + len(_SHARED_OUTPUT):
        body = "".join(
            _SHARED_LEAVES[f] if isinstance(f, int) else f for f in fragments
        )
        return _SHARED_PREFIX + body + _SHARED_OUTPUT
    return "".join(_LEAVES[f] if isinstance(f, int) else f for f in fragments)


def _crossed(children: tuple[int, ...], start: int) -> bool:
    """Share crossed blocks that have at least one nonconstant child."""
    a, b, c, d = children[start : start + 4]
    return a == d and b == c and max(a, b) >= 2


def yayimhere_like_esolang_ii_request(request: GenerationRequest) -> Program:
    """Emit one selector through the Boolean backend."""
    return yayimhere_like_esolang_ii(request.table)
