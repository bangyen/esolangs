"""Spell the table as a tree of pairs, or walk its states, in combinators.

The input digit, Church 49 or 50, swaps two continuations that many times.
The selected one carries its sibling and the preceding unused arguments
forward, as no combinator here drops one, and the output leaf places them and
the remaining input beyond Church 257, where they go unread.  The leaf numerals
are spelled closed-form: a numeral m applied to n is n^m, so 257 is
succ(16^2), 49 is 7^2 and 50 is 2*5^2.

The table is pairs ``r L (r R)`` over leaves i and r, which one picker applied
Church-n times halves per input ([ablations.pair_tree]), or over letters for two
rows, which the last input decodes (:data:`_ARGUMENTS`).  From six inputs the
leaves are arguments, which build that tree (:func:`_listed`).  A skip
reads each run of ignored inputs where that is shorter.  A constant table is skips
and one leaf.  A table few states answer repeats one reading term instead
(:func:`_walked`, [ablations.state_machine]).

Size:
    The pair tree is 6T+26bl(n)+50bit_count(n)+947 chars, and at most T+52bl(m)+
    100bit_count(m)+1237 for m = n-1 on listed two-row letters.
    n=4 parity: 897 chars; n=8 random 1847: 1,795 chars;
    n=12 random 1847: 5,841 chars; n=8 first input: 1,081 chars.
"""

from collections.abc import Sequence
from itertools import groupby

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.lookup import constant_output
from esolangs.generation.machine import machine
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
            # r a f x = f x a: C f a, four characters shorter.
            result = _app("r", arg, bare_function)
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


def _text(term: _Term) -> str:
    return "".join(_tokens(term))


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


def _choose(zero: _Term, one: _Term, *rest: _Term) -> _Term:
    """Put the arm digit ``ch`` picks first and its sibling second.

    C undoes itself, so numeral 49 leaves one swap and 50 none.
    """
    return _app("ch", _C, "i", one, zero, *rest)


def _leaf(bit: int) -> _Term:
    output = _app(_PAIR, _DIGITS[bit], _app(_PAIR, _STOP, _app("stream", "junk")))
    return _lambda(output, "junk", "stream")


_LEAF_TERMS = _leaf(0), _leaf(1)


def _last_arms() -> _Term:
    """Select the leaf with i or r, putting its sibling and tail in the junk."""
    arms = [
        _lambda(_app(leaf, _app("unused", "tail", "junk")), "unused", "tail", "junk")
        for leaf in _LEAF_TERMS
    ]
    return _lambda(_app("bit", *arms), "bit")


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
    callback = _lambda(_choose(zero, one, "next", "data", "junk"), "ch")
    return _lambda(_app("stream", callback), "next", "data", "junk", "stream")


def _pick_done() -> _Term:
    """A leaf i or r selects its output arm: r a0 a1 j s = a1 j a0 s."""
    arm0, arm1 = (
        _lambda(_app(leaf, _app("other", "x"), "stream"), "other", "x", "stream")
        for leaf in _LEAF_TERMS
    )
    return _lambda(_app("bit", arm0, arm1, "junk", "tail"), "bit", "junk", "tail")


def _print_either() -> _Term:
    """``b`` as i prints a 0 and as C a 1; the other digit joins the junk."""
    ends = _app(_PAIR, _STOP, _app("stream", _app("other", "junk")))
    show = _lambda(_app(_PAIR, "digit", ends), "digit", "other", "junk", "stream")
    return _lambda(_app("b", show, *_DIGITS), "b")


def _arm(bit: int, unused: int) -> _Term:
    """Go on to the printer after ``unused`` arguments, putting them in the junk."""
    names = [f"x{i}" for i in range(unused)]
    output = _app("print", _C if bit else "i", _app(*names, "junk"))
    return _lambda(output, *names, "print", "junk")


def _coded_done(later: int) -> str:
    """Read an input and ``later`` ignored ones; apply the leaf's code.

    In :data:`_ARGUMENTS` ``s x y`` is ``x y`` where the input s is 0 and
    ``y x`` where it is 1: s is C applied to T 49 or 50 times.  An ignored
    input's digit joins the junk.
    """
    junk: _Term = "junk"
    for i in range(later):
        junk = _app(f"ch{i}", junk)
    done = _app(_lambda(_app("code", *_ARGUMENTS), "s"), _app("ch", _C, _T))
    done = _app(done, junk, "stream")
    for name in (*(f"ch{i}" for i in reversed(range(later))), "ch"):
        done = _app("stream", _lambda(done, name, "stream"))
    return _text(_lambda(done, "code", "junk", "stream"))


def _skip_input() -> _Term:
    """Read an ignored input into junk and keep the whole pair tree."""
    callback = _lambda(_app("next", "data", _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "next", "data", "junk", "stream")


_LAST_ARMS = _last_arms()
_PICK_TERM, _SKIP_TERM = _pick(), _skip_input()
_PICK = _text(_PICK_TERM)
_PICK_DONE = _text(_pick_done())
_PICK_SKIP = _text(_SKIP_TERM)
#: How many of the last kept inputs a leaf may answer for.
_HELD = 0, 1
#: What a leaf for two rows is applied to: L, the input s, C, D, E, F and the
#: printer, where L x y z = z x y, C x = x U D, and D prints a 1 and U, E and F
#: a 0.  No combinator drops an argument, so each arm takes those left over:
#: U and D four, E three, F two.  A leaf goes on with these as
#:
#:     e  L s (C D E) F      F s (C D E)                    0 either way
#:     m  L L s C D E F      C L s D E F = s U D s D E F    U on a 0, D on a 1
#:     r  s C L D E F        C L D E F = D U D E F on a 0,
#:                           L C D E F = E C D F on a 1
#:     i  L s C D E F        D s C E F                      1 either way
_ARGUMENTS = (
    _lambda(_app("z", "x", "y"), "x", "y", "z"),
    "s",
    _lambda(_app("x", _arm(0, 4), _arm(1, 4)), "x"),
    _arm(1, 4),
    _arm(0, 3),
    _arm(0, 2),
    _print_either(),
)
#: The leaf for each answer list, by the inputs it answers for.
_CODES = ("i", "r"), ("e", "m", "r", "i")


def _church(k: int) -> _Term:
    """Church k from its top two bits, doubling per later bit and adding its ones."""
    if k == 1:
        return "i"
    count = _app(_SUCC, _TWO) if bin(k)[3] == "1" else _TWO
    for bit in bin(k)[4:]:
        count = _app(_DOUBLE, count)
        if bit == "1":
            count = _app(_SUCC, count)
    return count


def _bound_runs(runs: Sequence[tuple[bool, int]], done: _Term) -> _Term:
    """Return ``λp.`` over ``runs`` of the reader ``p`` and of skips, then ``done``.

    ``W (r g (B B f)) p = f p (g p)`` puts a run ``f`` before the rest ``g``,
    in 23 characters and the count.
    """
    rest: _Term | None = None
    for used, run in reversed(runs):
        if not used:
            skip = _SKIP_TERM if run == 1 else _app(_church(run), _SKIP_TERM)
            if rest is None:
                done = _app(skip, done)
            else:
                rest = _app(_B, skip, rest)
        elif rest is None:
            rest = _app("r", done, _church(run))
        else:
            ahead = _B if run == 1 else _app(_B, _B, _church(run))
            rest = _app(_W, _app("r", rest, ahead))
    assert rest is not None
    return rest


def _pairs(truth_table: str, n: int, kept: tuple[int, ...], held: int = 0) -> str:
    """Church counts apply the picker to a balanced pair tree of the table.

    The tree holds the ``kept`` inputs, and a skip reads each run of the
    others; that costs more than it saves at small T.  A leaf answers
    ``2^held`` rows, read by the last kept input (:data:`_ARGUMENTS`).
    """
    codes = _CODES[held]
    table = read_at(truth_table, kept, n) if kept else truth_table[0]
    picked = kept[-1] if held else n
    done = _coded_done(n - 1 - picked) if held else _PICK_DONE
    runs = [
        (used, len(list(g))) for used, g in groupby(i in kept for i in range(picked))
    ]
    if sum(used for used, _ in runs) > 1:
        # Bind the picker once: that costs less than a second copy.
        text = _text(_app(_bound_runs(runs, "done"), _PICK_TERM))
        reader = text.replace("done", done)
    else:
        reader = done
        for used, run in reversed(runs):
            count = _text(_church(run))
            reader = f"^^{count}{_PICK if used else _PICK_SKIP}{reader}"
    leaves = [
        codes[int(table[at : at + (1 << held)], 2)]
        for at in range(0, len(table), 1 << held)
    ]
    listed = _listed(reader, leaves)
    while len(leaves) > 1:
        pairs = zip(leaves[::2], leaves[1::2], strict=True)
        leaves = [f"^^r{low}^r{high}" for low, high in pairs]
    tree = f"^^{reader}{leaves[0]}i"
    return min(tree, listed or tree, key=len)


#: ``λT k. T (B T (λx y. k (r x (r y))))``: collect twice as many leaves as ``T``.
_COLLECT = _text(
    _lambda(
        _app(
            "T",
            _app(
                _B,
                "T",
                _lambda(_app("k", _app("r", "x", _app("r", "y"))), "x", "y"),
            ),
        ),
        "T",
        "k",
    )
)


def _listed(reader: str, leaves: Sequence[str]) -> str | None:
    """Apply a collector to the leaves, which builds their tree and reads it.

    A leaf costs one ``^`` where a pair costs five characters.  ``i`` collects one
    leaf, and each doubling pairs the leaves of two collectors.
    """
    if len(leaves) < 2:
        return None
    count = _text(_church(len(leaves).bit_length() - 1))
    collect = f"^^^{count}{_COLLECT}i^^ri{reader}"
    return "^" * len(leaves) + collect + "".join(leaves)


_GO = _lambda(
    _app("f", "a", _app("b", "u", "junk"), "tail"), "a", "b", "u", "f", "junk", "tail"
)


def _state(width: int, j: int) -> str:
    """Return state ``j`` of ``width`` >= 2, its unused arguments merged in pairs.

    ``C a b c = a c b`` and ``r a b c = b c a`` are the two of width 2.
    ``B B X a b c = X a (b c)`` merges past the one kept and ``B X a b =
    X (a b)`` ahead of it; ``C X a b = X b a`` brings the second to the front.
    """
    if j == width - 1:
        return f"^{_B}" * (j - 1) + "r"
    first = f"^^{_B}{_B}" * (width - 1 - max(j, 1)) + _C
    return first if j == 0 else f"^{_B}" * (j - 1) + f"^{_C}{first}"


def _row(items: Sequence[_Term]) -> _Term:
    """Return ``λs. s x_1 .. x_k``: ``r x f s = f s x``."""
    row: _Term = "i"
    for item in items:
        row = _app("r", item, row)
    return row


def _step(low: Sequence[str], high: Sequence[str]) -> _Term:
    """Return ``STEP`` for the states a 0 and a 1 lead each state to."""
    row = _row([_row([one, zero]) for zero, one in zip(low, high, strict=True)])
    go = _app(row, "state", _app("ch", _C, _GO), "f", "junk", "tail")
    return _lambda(
        _app("stream", _lambda(go, "ch", "tail")), "f", "state", "junk", "stream"
    )


def _walked(table: str, kept: Sequence[int], n: int) -> str | None:
    """Walk a state machine over the ``kept`` inputs, one reading term repeated.

    State ``j`` of ``k`` is ``λa_1 .. a_k c. a_j c U`` with ``U`` the other
    arguments applied to each other: no combinator drops one, so they join the junk
    unevaluated.  ``T_j = λc. c h l`` holds the states a 1 and a 0 go to, and::

        STEP f s J st = st (λch tl. s T_1 .. T_k (ch C G) f J tl)
        G a b u f J tl = f a (b u J) tl

    An odd digit swaps ``h`` and ``l`` once, so ``G`` goes on with the state the
    input chose.  A Church numeral repeats ``STEP`` over a run of inputs, and an
    ignored one takes the pair tree's skip.  The last ``f`` gives the state a row
    of leaves ``i`` and ``r`` instead, which select the shared output arms.
    """
    found = machine(table)
    # A state's spelling needs another argument to keep.
    if found is None or (width := len(found.answers)) < 2:
        return None
    states = [_state(width, j) for j in range(width)]
    # A state never left on a bit may go anywhere.
    low, high = ([states[to or 0] for to in half] for half in found.moves)
    leaves = _row([_app("r", "r" if answer else "i", "i") for answer in found.answers])
    chain: _Term = _app("r", _LAST_ARMS, leaves)
    runs = [(on, len(list(run))) for on, run in groupby(i in kept for i in range(n))]
    step = _step(low, high)
    if sum(on for on, _ in runs) > 1:
        # The step is written once, however many runs repeat it.
        chain = _app(_bound_runs(runs, chain), step)
    else:
        for on, count in reversed(runs):
            once = step if on else _SKIP_TERM
            chain = _app(once if count == 1 else _app(_church(count), once), chain)
    return _text(_app(chain, states[found.start], "i"))


def _skip_to(rest: _Term) -> _Term:
    """Read an input into the junk, then go on as ``rest``."""
    callback = _lambda(_app(rest, _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "junk", "stream")


def _constant(bit: int, n: int) -> str:
    """Skip ``n`` inputs, spelled out or counted, to one leaf printing ``bit``."""
    spelled = leaf = _LEAF_TERMS[bit]
    for _ in range(n):
        spelled = _skip_to(spelled)
    counted = _app(_church(n), _lambda(_skip_to("next"), "next"), leaf)
    return min((_text(_app(term, "i")) for term in (spelled, counted)), key=len)


def yayimhere_like_esolang_ii(truth_table: str) -> str:
    """Return a program that prints the selected Boolean digit."""
    n = _validate_truth_table(truth_table)
    if (bit := constant_output(truth_table)) is not None:
        return _constant(int(bit), n)
    essential = tuple(essential_inputs(truth_table, n))
    # Skipping an ignored input costs more than its pairs in a small table.
    programs = [
        _pairs(truth_table, n, kept, held)
        for kept in (tuple(range(n)), essential)
        for held in _HELD
        if held == 0 or held < len(kept)
    ]
    walk = _walked(read_at(truth_table, essential, n), essential, n)
    return min([*programs, *([walk] if walk else [])], key=len)


def yayimhere_like_esolang_ii_request(request: GenerationRequest) -> Program:
    """Emit one selector through the Boolean backend."""
    return yayimhere_like_esolang_ii(request.table)
