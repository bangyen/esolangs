"""Build a lazy decision tree using positive Church numerals.

The input digit, Church 49 or 50, swaps two continuations that many times.
The selected continuation carries its sibling and the preceding unused
arguments forward. Each leaf emits one digit and places those arguments
and the remaining input beyond Church 257. The leaf numerals are
spelled closed-form: a numeral m applied to n is n^m, so 257 is
succ(16^2), 49 is 7^2 and 50 is 2*5^2. Every node emits fixed-size
syntax, so both construction time and output size are linear in T.
A run of two or more ignored inputs is one skip stacked by a Church count,
and a node whose arms open with the same skips picks its arm first and skips
once.  From three inputs an asymmetric tree also prices a shared output emitter
([ablations.shared_output_numerals]). A nonconstant symmetric table from
two inputs walks an R-pair list in
set-count order, carrying discarded arguments unevaluated; inputs the table
cannot tell apart take a weight a class in tails over the outputs by a count
a class (:func:`_classed_list`).  A negative weight takes them on a 0.
Either races a pair tree, the table as pairs ``r L (r R)`` over leaves
i and r, which one picker applied Church-n times halves per input
([ablations.pair_tree]); a leaf may be a code for 2 or 4 rows, which the last
one or two inputs decode (:data:`_CODES`); a skip reads each run of ignored inputs where
that is shorter.  Where the leading inputs leave only two tables, one program
finds which and a second reads that bit first (:func:`_split`).  A table few
states answer races one reading term repeated
(:mod:`esolangs.languages.yayimhere_like_esolang_ii.walk`,
[ablations.state_machine]), or reading at two places in turn, two numbers' bits
in step: a < b on six bits each, 9,607 -> 1,583 chars.  The shortest ships.

Size:
    47 chars per node, 30 per skip, 473 per crossed pair, 325 or 283 per
    unshared leaf. A run of k >= 2 skips is 26bl(k)+50bit_count(k >> 1)-38,
    plus 30 for odd k; an echo is 54 and one stack of its k skips. A shared
    leaf costs 21 chars with a 646-char wrapper.
    The pair tree is 6T+26bl(n)+50bit_count(n)+947 chars, 3T+26bl(m)+
    50bit_count(m)+1047 for m = n-1 on two-row codes, and at most 2T+26bl(m)+
    50bit_count(m)+1243 for m = n-2 on four-row ones.
    n=4 parity: 893 chars; n=8 random 1847: 1,889 chars;
    n=12 random 1847: 8,967 chars; n=8 first input: 853 chars.
    First half's count above the second's, twelve inputs: 9,451 -> 1,629 chars.
"""

import re
from collections.abc import Sequence
from functools import cache
from itertools import groupby

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_tables,
)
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


def _branch(child: _Term) -> _Term:
    return _lambda(_app(child, _app("unused", "prior")), "unused", "prior")


def _node(left: _Term, right: _Term) -> _Term:
    callback = _lambda(
        _choose(_branch(left), _branch(right), "junk", "tail"),
        "ch",
        "tail",
    )
    return _lambda(_app("stream", callback), "junk", "stream")


def _leaf(bit: int) -> _Term:
    output = _app(_PAIR, _DIGITS[bit], _app(_PAIR, _STOP, _app("stream", "junk")))
    return _lambda(output, "junk", "stream")


# The zero arm is spelled first.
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


def _list_step(weight: int = 1) -> _Term:
    """Read a digit, taking ``weight`` tails on one, the unused branch kept.

    A negative weight takes them on zero.
    """
    size = abs(weight)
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
    if size > 1:
        # Spelled once around its inner step: a weight can be a quarter of the
        # table, and abstracting each level rescans the ones inside it.
        level = _lambda(
            _app("tail", "take", "unused", "f", _app("bit", "junk")),
            "bit",
            "tail",
            "unused",
            "f",
            "junk",
        )
        before, after = "".join(_tokens(level)).split("take")
        inner = "".join(_tokens(take))
        take = before * (size - 1) + inner + after * (size - 1)
    one = _lambda(_app("data", take, "unused", "f"), "unused", "f", "data")
    # The selected arm receives its sibling, continuation, cursor, junk, and
    # input tail.
    if weight < 0:
        zero, one = one, zero
    callback = _lambda(_choose(zero, one, "f", "data", "junk"), "ch")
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


def _list(outputs: str) -> _Term:
    """Return the outputs as R-pairs, ``r b (r d) s = s b d``."""
    data: _Term = "i"
    for bit in reversed(outputs):
        # i selects the first output arm, r the second.
        data = _app("r", "i" if bit == "0" else "r", _app("r", data))
    return data


def _classed_list(weights: Sequence[int], outputs: str) -> str:
    """Take each set input's weight in tails, a step a distinct weight bound once."""
    reader = _LIST_DONE
    for weight in reversed(weights):
        reader = _app(f"step{weight}", reader)
    distinct = sorted({*weights})
    reader = _lambda(reader, *(f"step{weight}" for weight in distinct))
    steps = (_list_step(weight) if weight else _SKIP_TERM for weight in distinct)
    return "".join(_tokens(_app(reader, *steps, _list(outputs), "i")))


def _profile_list(outputs: str) -> str:
    """Read the whole input, then print the head of the remaining list."""
    data = _list(outputs)
    reader = _app(_T, _LIST_DONE)
    for _ in range(len(outputs) - 2):
        reader = _app(_ITERATE, reader)
    return "".join(_tokens(_app(reader, _LIST_STEP, data, "i")))


_CROSSED = "^^" + "".join(
    _tokens(
        _lambda(_node(_node("left", "right"), _node("right", "left")), "left", "right")
    )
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
    callback = _lambda(_choose(zero, one, "next", "data", "junk"), "ch")
    return _lambda(_app("stream", callback), "next", "data", "junk", "stream")


def _pick_done() -> _Term:
    """A leaf i or r selects its output arm: r a0 a1 j s = a1 j a0 s."""
    arm0, arm1 = (
        _lambda(_app(leaf, _app("other", "x"), "stream"), "other", "x", "stream")
        for leaf in _LEAF_TERMS
    )
    return _lambda(_app("bit", arm0, arm1, "junk", "tail"), "bit", "junk", "tail")


def _arm(bit: int, unused: int) -> _Term:
    """Print ``bit``, putting a code's ``unused`` arguments in the junk."""
    names = [f"x{i}" for i in range(unused)]
    output = _app(_LEAF_TERMS[bit], _app(*names, "junk"), "stream")
    return _lambda(output, *names, "junk", "stream")


def _coded_done(arguments: tuple[_Term, ...], reads: Sequence[str]) -> str:
    """Read ``reads`` and apply the leaf's code to ``arguments``.

    There ``s x y`` is ``x y`` where the input s is 0 and ``y x`` where it
    is 1: s is C applied to T 49 or 50 times.  An input read as "" is
    ignored: its digit joins the junk.
    """
    used = [name for name in reads if name]
    junk: _Term = "junk"
    for i, name in enumerate(reads):
        if not name:
            junk = _app(f"ch{i}", junk)
    done = _lambda(_app("code", *arguments), *used)
    done = _app(done, *(_app(f"ch{reads.index(x)}", _C, _T) for x in used))
    done = _app(done, junk, "stream")
    for i in reversed(range(len(reads))):
        done = _app("stream", _lambda(done, f"ch{i}", "stream"))
    return "".join(_tokens(_lambda(done, "code", "junk", "stream")))


def _skip_input() -> _Term:
    """Read an ignored input into junk and keep the whole pair tree."""
    callback = _lambda(_app("next", "data", _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "next", "data", "junk", "stream")


_PICK_TERM, _SKIP_TERM = _pick(), _skip_input()
_PICK = "".join(_tokens(_PICK_TERM))
_PICK_DONE = "".join(_tokens(_pick_done()))
_PICK_SKIP = "".join(_tokens(_SKIP_TERM))
#: What a leaf for 2^h rows is applied to, with s and t the inputs it decodes,
#: and the leaf for each answer list, by h.  The arguments were found by
#: annealing: a code only rearranges and repeats them, since no combinator here
#: drops one, so every code ends on its arm with the same number left over.
_CODES: dict[int, tuple[tuple[_Term, ...], tuple[str, ...]]] = {
    0: ((), ("i", "r")),
    1: (
        ("s", _app("r", _arm(0, 2)), _app("r", "a"), _arm(1, 2)),
        ("r", "a", "m", "i"),
    ),
    2: (
        (
            "s",
            _app("h", _app("a", "a"), "t"),
            _app("m", _app("r", "i")),
            _app("r", _app("m", _app("m", _arm(1, 4)))),
            _app("r", "a"),
            _app("h", _arm(0, 4), "h"),
        ),
        (
            *("^ei", "i", "m", "^ai", "^ar", "r", "^hh", "^rh"),
            *("^ea", "^ha", "^am", "^ra", "^ri", "a", "h", "^er"),
        ),
    ),
}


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


def _skip_wrap() -> _Term:
    """A skip still awaiting its child, so a Church count can stack it."""
    callback = _lambda(_app("child", _app("ch", "junk"), "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "child", "junk", "stream")


def _echo(chain: _Term, left: _Term, right: _Term) -> _Term:
    """A node whose arms both open with the same skips: pick, then skip once."""
    pick = _choose(_branch(left), _branch(right))
    callback = _lambda(_app(chain, pick, "junk", "tail"), "ch", "tail")
    return _lambda(_app("stream", callback), "junk", "stream")


_SKIP_WRAP = _skip_wrap()
# The text around an echo's chain K and arms L, R, with those letters between.
_ECHO = re.split("([KLR])", "".join(_tokens(_echo("K", "L", "R"))))


@cache
def _stack(count: int) -> str:
    """``count`` skips as one Church-iterated wrapper, less its ``^`` and child."""
    return "".join(_tokens(_app(_church(count), _SKIP_WRAP)))


def _run(count: int) -> tuple[str, int]:
    """The read of ``count`` ignored inputs: a prefix and how many plain skips.

    From two, Church ``count`` less its low bit stacks the skips: dropping a
    one costs 50 characters of numeral, an odd plain skip 30, a higher bit
    more.
    """
    if count < 2:
        return "", count
    return "^" + _stack(count & ~1), count & 1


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
    ``2^held`` rows, read by the last kept inputs (:data:`_CODES`).
    """
    arguments, codes = _CODES[held]
    table = read_at(truth_table, kept, n) if kept else truth_table[0]
    picked = kept[-held] if held else n
    reads = dict(zip(kept[-held:], "st", strict=False)) if held else {}
    done = (
        _coded_done(arguments, [reads.get(i, "") for i in range(picked, n)])
        if held
        else _PICK_DONE
    )
    runs = [
        (used, len(list(g))) for used, g in groupby(i in kept for i in range(picked))
    ]
    if sum(used for used, _ in runs) > 1:
        # Bind the picker once: that costs less than a second copy.
        text = "".join(_tokens(_app(_bound_runs(runs, "done"), _PICK_TERM)))
        tokens = ["^^", text.replace("done", done)]
    else:
        text = done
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
        if stop - start == 1 << held:
            tokens.append(codes[int(table[start:stop], 2)])
            continue
        middle = (start + stop) // 2
        tokens.append("^^r")
        pending.extend(((middle, stop), "^r", (start, middle)))
    tokens.append("i")
    return "".join(tokens)


def _split(truth_table: str, n: int) -> list[str]:
    """Return the programs that look up a bit, then read it as an input.

    The first program's digit is consed onto the whole input, which the
    second reads again, skipping the inputs the bit stands for.  Nothing
    can drop a term, so the first output's tail is the second's junk.
    """
    programs = []
    for m, bits, rest in split_tables(truth_table, n):
        half = len(rest) // 2
        wide = rest[:half] * (1 << m) + rest[half:] * (1 << m)
        # Its trailing i is that junk, so it may not share an emitter.
        second = _program(wide, share_output=False)
        assert (second[0], second[-1]) == ("^", "i")
        then = _lambda(
            _app(second[1:-1], "junk", _app(_PAIR, "bit", "stream")), "bit", "junk"
        )
        top = _lambda(_app(_program(bits), "stream", then), "stream")
        programs.append("".join(_tokens(top)))
    return programs


def yayimhere_like_esolang_ii(truth_table: str) -> str:
    """Return a program that prints the selected Boolean digit."""
    n = _validate_truth_table(truth_table)
    return min([_program(truth_table), *_split(truth_table, n)], key=len)


def _program(truth_table: str, *, share_output: bool = True) -> str:
    """Return the shortest single lookup of ``truth_table``."""
    n = _validate_truth_table(truth_table)
    if n >= 2 and (outputs := counted_outputs(truth_table, n)) is not None:
        selector = _profile_list(outputs)
    else:
        selector = _tree(truth_table, share_output=share_output and n >= 3)
    classed = counted_lookup(input_weights(truth_table, n))
    if classed is not None and len({*classed.weights}) > 1:
        selector = min(selector, _classed_list(*classed), key=len)
    for signed in signed_lookups(input_weights(truth_table, n)):
        selector = min(selector, _classed_list(*signed), key=len)
    # walk.py builds on this module's terms.
    from esolangs.languages.yayimhere_like_esolang_ii.walk import walked, walked_halves

    kept = essential_inputs(truth_table, n)
    if kept and (walk := walked(read_at(truth_table, kept, n), kept, n)) is not None:
        selector = min(selector, walk, key=len)
    if (walk := walked_halves(truth_table, n)) is not None:
        selector = min(selector, walk, key=len)
    pairs = (
        _pairs(truth_table, n, kept, held)
        for kept in (tuple(range(n)), tuple(essential_inputs(truth_table, n)))
        for held in _CODES
        if held == 0 or held < len(kept)
    )
    return min(selector, *pairs, key=len)


def _tree(truth_table: str, *, share_output: bool = False) -> str:
    """The lazy decision tree, sharing only crossed blocks."""
    ids = subtree_ids(truth_table)

    def ignored(depth: int, index: int) -> int:
        """How many inputs in a row the subtree here ignores."""
        count = 0
        while depth + 1 < len(ids) and (
            ids[depth + 1][index * 2] == ids[depth + 1][index * 2 + 1]
        ):
            depth, index, count = depth + 1, index * 2, count + 1
        return count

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
        if run := ignored(depth, index):
            prefix, plain = _run(run)
            fragments.append(prefix + _SKIP_BEFORE * plain)
            pending.extend((_SKIP_AFTER * plain, (depth + run, index << run)))
        elif depth + 2 < len(ids) and _crossed(ids[depth + 2], child * 2):
            fragments.append(_CROSSED)
            pending.extend(((depth + 2, child * 2 + 1), (depth + 2, child * 2)))
        elif shared := min(ignored(depth + 1, child), ignored(depth + 1, child + 1)):
            # 54 + a stack of k against 47 + two runs of k: shorter from k = 1.
            below = depth + 1 + shared
            parts: dict[str, str | tuple[int, int]] = {
                "K": _stack(shared),
                "L": (below, child << shared),
                "R": (below, (child + 1) << shared),
            }
            pending.extend(parts.get(part, part) for part in reversed(_ECHO))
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
