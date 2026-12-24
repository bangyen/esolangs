"""Kiss Boolean program generator: the table's decision tree, read by ``S``.

A node is ``S(A)(B)``: with two arguments the head ``S`` reads a bit and
continues as ``A`` on 0, ``B`` on 1.  A leaf is ``KK``, which outputs 0 and
halts on the ``K`` left, or ``SK``, which outputs 1 and halts.  A node whose
halves agree above the leaves still reads its bit, as ``SS(SKK)X``: that
reduces to ``S X (SKK X)``, whose two branches both reach ``X``, written
once.  Output follows the last read: a constant over the last bits is the same
skip over a leaf (``S(KK)(KK)`` for one bit; printing first was 3 chars, 7
for two, shorter but wrote before the input was read). A run of skips may
instead apply a Church numeral to the skip, and a node over the two
constants shares one drain, ``S f g D`` for ``S (D 0) (D 1)`` (first input
alone: 131 to 107 chars at n=8, 203 to 129 at n=12; about 10 steps a bit
against 4). Symmetric tables race
shared levels at small arities. From eight inputs a list stores the outputs
by set count and each input one takes its tail; inputs the table cannot tell
apart take a weight a class in tails (:func:`_classed_list`).  A negative
weight takes them on a zero.  Every table also races
:func:`_shared`: one term a level over the level's distinct subtables,
whose state is a selector, so a narrow table pays per level, not per row.
A dense table instead stores its entries once (:func:`lookup`), and where the
leading inputs leave only two tables, two such lists (:func:`_halves`).
A rest that splits again takes another.
A table that few states answer (:mod:`esolangs.generation.machine`) races one
such term for every level, repeated by a numeral (:func:`_walk`): two adjacent
ones at n=12 1,700 -> 248 chars.  :func:`_paired` walks two numbers' bits in
step: ``a < b`` at n=12 4,403 -> 485 chars.

Size:
    Worst 7T-5 chars through n=5 (no equal halves), 359 and 429 at n=6, 7
    (parity of four inputs), then the lookup's T+11n+175; n=4 parity: 89
    chars, n=10 parity: 198 chars (7,163 as a tree).
    The list costs 26n+74 chars; n=10 majority: 334 chars.  The shared
    levels cost 55 chars a level plus their selector vectors: on a narrow
    mod-3 counter (three subtables a level) 1,072 chars at n=8 (1,787 as a
    tree), 1,630 at n=12 (28,667) and 2,202 at n=16 (458,747).  Their
    state thunks are forced only at the leaves, so workspace charged per
    shared reference can reach T**2: workspace is traded for size.
    First half's count above the second's, twelve inputs: 3,206 -> 468 chars.
"""

from collections import Counter
from collections.abc import Sequence
from functools import cache
from itertools import groupby, pairwise

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.machine import Machine, machine, paired, ranked
from esolangs.generation.projection import (
    counted_lookup,
    essential_inputs,
    input_weights,
    read_at,
    signed_lookups,
    split_chains,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

type _Term = str | tuple[_Term, _Term]

#: Each leaf outputs its bit and halts.
_LEAF = {"0": "KK", "1": "SK"}
_LEAF_TERM: dict[str, _Term] = {"0": ("K", "K"), "1": ("S", "K")}
#: Reads a bit and continues with the term that follows, either way.
_SKIP = "SS(SKK)"
_I: _Term = ("S", "K"), "K"  # S K K x -> x
#: ``λr s. SKIP (r s)``: a level that reads its bit and keeps the state.
_PASS = f"S(K({_SKIP}))"


def kiss(truth_table: str) -> str:
    """Build a Kiss program printing ``truth_table[row]`` for the inputs."""
    n = _validate_truth_table(truth_table)
    best = _unshared(truth_table, n)
    if len(set(truth_table)) > 1:
        best = min(best, lookup(truth_table), key=len)
        projected = input_weights(truth_table, n)
        if (classed := counted_lookup(projected)) is not None:
            best = min(best, _classed_list(classed.table, classed.weights), key=len)
        for signed in signed_lookups(projected):
            best = min(best, _classed_list(signed.table, signed.weights), key=len)
        for tables in split_chains(truth_table, n):
            best = min(best, _halves(tables), key=len)
        used = essential_inputs(truth_table, n)
        if found := machine(read_at(truth_table, used, n)):
            best = min(best, _walk(found, n, used), key=len)
        best = min(best, _paired(truth_table, n) or best, key=len)
    return _shared(truth_table, n, len(best)) or best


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
#: Church zero ``K I`` and successor ``S B``.
_ZERO = "K(SKK)"
_B = "S(KS)K"
_SUCC = "S(S(KS)K)"


def _numeral(count: int) -> str:
    """The Church numeral ``count`` >= 1."""
    return f"{_SUCC}(" * (count - 1) + f"{_SUCC}({_ZERO})" + ")" * (count - 1)


def lookup(truth_table: str) -> str:
    """Absorb the stored entries into closures a level at a time, reading each.

    ``N STEP 0 B (λx. x K)`` then the entries over the essential inputs,
    ``S`` for 1 and ``K`` for 0: the numeral N iterates :data:`_STEP` from
    the absorber ``P_1 = B`` and the leaf selector, so the result takes all
    T entries, packs each half into a closure and reads with ``S u v`` (a
    read needs the whole expression to be ``S`` and two arguments).  The
    chosen entry prints its bit and halts on the ``K`` after it.  With an
    ignored input, the levels, input 0
    innermost, are ``λt.`` over numerals of t for runs of essential inputs
    and :data:`_IGNORE` for the rest, applied to STEP.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    stored = "".join("S" if bit == "1" else "K" for bit in entries)
    rest = f"(S(KS)K)(S(SKK)(KK)){stored}"
    if len(kept) == n:
        return f"{_numeral(n)}({_STEP})({_ZERO}){rest}"
    # chain = λt. levels: a run is S N rest, an ignored input S(K IGN) rest,
    # and a t-free innermost tail K(tail).
    tail, i = _ZERO, 0
    while i < n and i not in kept:
        tail, i = f"{_IGNORE}({tail})", i + 1
    chain = f"K({tail})"
    while i < n:
        run = i
        while i < n and i in kept:
            i += 1
        if i > run:
            chain = f"S({_numeral(i - run)})({chain})"
        while i < n and i not in kept:
            chain, i = f"S(K({_IGNORE}))({chain})", i + 1
    return f"{chain}({_STEP}){rest}"


def _levels(kept: Sequence[int], inputs: range, tail: _Term) -> _Term:
    """Return ``inputs``' levels over ``tail``, with STEP the variable ``t``."""
    for wanted, run in groupby(inputs, lambda i: i in kept):
        count = len(list(run))
        if wanted:
            tail = (_numeral(count), "t"), tail
            continue
        for _ in range(count):
            tail = _IGNORE, tail
    return tail


def _halves(tables: Sequence[str]) -> str:
    """Absorb each table, whose first read is the entry of the one before chosen.

    ``K`` and ``S`` as ``x`` make ``x (K K) (S K) K u v`` one of ``u`` and ``v``.
    That stands for ``S u v`` in the first input's STEP, and nothing reads
    before the first table's entries, last in the program, are absorbed as well.
    """
    found: _Term = "x"
    for arg in (("K", "K"), ("S", "K"), "K", "u", "v"):
        found = found, arg
    pick = _abstract("x", found)
    levels: _Term = _ZERO
    stored = ""
    for at, table in enumerate(tables):
        inputs = len(table).bit_length() - 1
        kept = essential_inputs(table, inputs)
        tail: _Term = _ZERO
        if at:
            half = _abstract("v", ((levels, _B), pick))
            inner = _abstract("u", (("p", half), "s"))
            tail = _abstract("p", _abstract("s", (("p", inner), "s")))
        levels = _levels(kept, range(at > 0, inputs), tail)
        stored = read_at(table, kept, inputs) + stored
    leaf = _abstract("x", ("x", "K"))
    stored = stored.translate(str.maketrans("01", "KS"))
    return _render((_abstract("t", ((levels, _B), leaf)), _STEP)) + stored


@cache
def _church(count: int) -> str:
    """The shortest Church numeral ``count`` >= 1 by successors and products."""
    if count == 1:
        return "SKK"
    forms = [f"{_SUCC}({_church(count - 1)})"]
    forms += [
        f"S(K({_church(a)}))({_church(count // a)})"
        for a in range(2, count)
        if count % a == 0
    ]
    return min(forms, key=len)


@cache
def _drain(count: int) -> str:
    """``λx. R^count x`` for the skip R: nested, composed or a numeral."""
    composed = _SKIP
    for _ in range(count - 1):
        composed = f"S(K({_SKIP}))({composed})"
    nested = f"{_SKIP}(" * (count - 1) + _SKIP + ")" * (count - 1)
    # Nested spells λx only applied; it costs its 9 chars a level written out.
    return min(composed, f"{_church(count)}({_SKIP})", key=len) if count > 1 else nested


def _constant(count: int, leaf: str) -> str:
    """Read ``count`` >= 1 bits, then the leaf: skips and a doubled leaf, or a drain."""
    written = f"{_SKIP}(" * (count - 1) + f"S({leaf})({leaf})" + ")" * (count - 1)
    return min(written, f"{_drain(count)}({leaf})", key=len)


def _split(count: int, zero: str, one: str) -> str:
    """Read a bit, then ``count`` ignored bits and the leaf it chose.

    ``S f g D`` is ``S (D zero) (D one)`` with the drain D written once.
    """
    written = f"S({_constant(count, zero)})({_constant(count, one)})"
    shared = f"S(S(KS)(S(SKK)(K({zero}))))(S(SKK)(K({one})))({_drain(count)})"
    return min(written, shared, key=len)


def _unshared(truth_table: str, n: int) -> str:
    """Return the tree, the counted levels or the profile list."""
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
        # A run of skips: one drain for the run.
        run = 0
        while (
            depth + run + 1 < n
            and ids[depth + run][k << run] >= 2
            and ids[depth + run + 1][2 * k << run]
            == ids[depth + run + 1][(2 * k << run) + 1]
        ):
            run += 1
        if run:
            # Written out, a skip costs 9 chars a level.
            drain = _drain(run)
            if len(drain) + 2 < 9 * run:
                parts.append(drain + "(")
                work += [")", (depth + run, k << run)]
            else:
                parts.append(f"{_SKIP}(" * run)
                work += [")" * run, (depth + run, k << run)]
            continue
        node = ids[depth][k]
        if node < 2:
            parts.append(_constant(n - depth, _LEAF[str(node)]))
            continue
        lo, hi = 2 * k, 2 * k + 1
        pair = ids[depth + 1][lo], ids[depth + 1][hi]
        if depth + 1 < n and sorted(pair) == [0, 1]:
            parts.append(_split(n - depth - 1, *(_LEAF[str(c)] for c in pair)))
        else:
            parts.append("S(")
            work += [")", (depth + 1, hi), ")(", (depth + 1, lo)]
    tree = "".join(parts)
    if outputs is not None:
        return min(tree, _render(_counted(outputs)), key=len)
    return tree


#: λr s. r (v s), for a vector v.
_KS: _Term = "K", "S"
_THEN: _Term = "S", (("S", _KS), "K")


def _shared(truth_table: str, n: int, limit: int) -> str | None:
    """Compose one term a level over its distinct subtables, if under ``limit``.

    Level d's state is a selector over its w distinct subtables, and
    ``R = λr s. S (r (A s)) (r (C s))`` reads a bit, where the vectors
    ``A = λs. s A_1 .. A_w`` and ``C`` hold each subtable's child selectors.
    ``R_n`` is the leaf vector.  The program is ``R_0 (R_1 (.. R_n)) I``:
    ``R_d`` is spelled once, whatever the number of rows below it.  Sizes
    are priced before any term is built, so wide tables cost O(T).
    """
    ids = subtree_ids(truth_table)
    nodes = [list(dict.fromkeys(level)) for level in ids]
    vectors: list[tuple[list[int], list[int]]] = []
    length = 5 + _vector_length([7] * len(nodes[n]))  # (SKK) and R_n
    for depth in range(n):
        index = {node: j for j, node in enumerate(nodes[depth + 1])}
        level = ids[depth + 1]
        children = {
            node: (index[level[2 * k]], index[level[2 * k + 1]])
            for k, node in enumerate(ids[depth])
        }
        width = len(nodes[depth + 1])
        halves = (
            [children[node][0] for node in nodes[depth]],
            [children[node][1] for node in nodes[depth]],
        )
        # R's fixed spelling around both vectors, and the parentheses around
        # the composition it is applied to.
        length += 55 + sum(
            _vector_length([3 + _paren(_select_length(width, j)) for j in half])
            for half in halves
        )
        if length >= limit:
            return None
        vectors.append(halves)
    program: _Term = _vector([_LEAF_TERM[str(bit)] for bit in nodes[n]])
    for depth in range(n - 1, -1, -1):
        width = len(nodes[depth + 1])
        zero, one = (
            _vector([_select(width, j) for j in half]) for half in vectors[depth]
        )
        reader = ("S", ("K", ("S", _KS))), (_THEN, ("K", zero))
        program = (("S", (("S", _KS), reader)), (_THEN, ("K", one))), program
    source = _render((program, _I))
    assert len(source) == length, (len(source), length)
    return source


def _paren(length: int) -> int:
    """Return an argument's rendered length: compound arguments add two."""
    return length if length == 1 else length + 2


def _walk(found: Machine, n: int, kept: Sequence[int]) -> str:
    """Repeat one reading term over ``found``'s states, one input in ``kept`` each.

    The state is a selector of :func:`_shared`'s, whose ``R`` is the same at
    every level: a run of m inputs is ``N_m R``, and an ignored one reads and
    goes on alike.  Between runs ``R`` is bound once.
    """
    width = len(found.answers)
    moves, answers, start = ranked(found, lambda j: _select_length(width, j))
    zero, one = (_vector([_select(width, j) for j in half]) for half in moves)
    step = _reading(zero, one)
    leaves = _vector([_LEAF_TERM[str(int(answer))] for answer in answers])
    runs = [(on, len(list(run))) for on, run in groupby(i in kept for i in range(n))]
    bound = sum(on for on, _ in runs) > 1
    term = leaves
    for on, count in reversed(runs):
        if on:
            term = (_church(count), "t" if bound else step), term
            continue
        for _ in range(count):
            term = _PASS, term
    if bound:
        term = _abstract("t", term), step
    return _render((term, _select(width, start)))


def _reading(zero: _Term, one: _Term) -> _Term:
    """Return the term that reads and gives the state the moves of that bit."""
    reader = ("S", ("K", ("S", _KS))), (_THEN, ("K", zero))
    return ("S", (("S", _KS), reader)), (_THEN, ("K", one))


def _paired(truth_table: str, n: int) -> str | None:
    """Walk two numbers' bits in step, or return None without such a machine.

    ``S (c (C . G_0)) (c (C . G_1))`` reads a bit of the first number and
    appends to ``C`` the reading step whose moves follow it.  A numeral
    repeats that for the first number; ``C``, run on the answers and the start,
    then reads the second.
    """
    if (found := paired(truth_table, n)) is None:
        return None
    rows, answers = [*zip(*found.moves, strict=True)], found.answers
    width, half = len(answers), n // 2
    uses = Counter(to for row in rows for to in (0, *row) if to is not None)
    used = sorted(range(width), key=lambda state: -uses[state])
    cheap = sorted(range(width), key=lambda j: _select_length(width, j))
    code: dict[int | None, int] = dict(zip(used, cheap, strict=True))
    # A move no row makes takes the state spelled shortest.
    code[None] = cheap[0]
    old = sorted(range(width), key=code.__getitem__)
    vectors = [
        _vector([_select(width, code[rows[state][pair]]) for state in old])
        for pair in range(4)
    ]
    leaves = _vector([_LEAF_TERM[str(int(bool(answers[state])))] for state in old])
    # d g C is c (C . g).
    after: _Term = ("S", ("K", "c")), ("S", ("K", "C"))
    zero, one = (("d", _reading(*vectors[at : at + 2])) for at in (0, 2))
    pick = _abstract("d", (("S", zero), one)), after
    reader = _abstract("c", _abstract("C", pick))
    finish = _abstract("C", (("C", leaves), _select(width, code[0])))
    return _render((((_church(half), reader), finish), _I))


def _vector(items: Sequence[_Term]) -> _Term:
    """λs. s x_1 .. x_k, spelled as bracket abstraction spells it."""
    term: _Term = ("S", _I), ("K", items[0])
    for item in items[1:]:
        term = ("S", term), ("K", item)
    return term


def _vector_length(items: Sequence[int]) -> int:
    """Rendered length of :func:`_vector`, given each ``(K x)``'s length."""
    return 6 + items[0] + sum(3 + item for item in items[1:])


def _select(width: int, j: int) -> _Term:
    """λa_0 .. a_{width-1}. a_j: K once per argument skipped."""
    rest = width - 1 - j
    term: _Term = _I if rest == 0 else "K"
    for _ in range(rest - 1):
        term = ("S", ("K", "K")), term
    for _ in range(j):
        term = "K", term
    return term


def _select_length(width: int, j: int) -> int:
    """Rendered length of :func:`_select`."""
    rest = width - 1 - j
    core = 3 if rest == 0 else 1 if rest == 1 else 7 * rest - 8
    if j == 0:
        return core
    return core + 3 * j if core > 1 else 3 * j - 1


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


def _list(outputs: str) -> _Term:
    """Return Church pairs, ``b p = λs. s b p``; the last only gives its head."""
    data: _Term = "K", _LEAF[outputs[-1]][0]
    for bit in reversed(outputs[:-1]):
        data = ("S", (("S", _I), ("K", _LEAF[bit][0]))), ("K", data)
    return data


def _classed_list(outputs: str, weights: Sequence[int]) -> str:
    """Read an input at a time, a one taking its weight in tails.

    A step a distinct weight, ``f x -> S (f x) (f (tail^w x))``, bound once and
    named once an input; an ignored input's takes no tail on either bit and a
    negative weight's takes them on a zero.
    """
    body: _Term = _abstract("x", (("x", "K"), "K"))
    for weight in reversed(weights):
        body = f"<{weight}>", body
    steps: list[_Term] = []
    for weight in sorted({*weights}):
        body = _abstract(f"<{weight}>", body)
        rest: _Term = "x"
        for _ in range(abs(weight)):
            rest = rest, ("K", _I)
        zero, one = (rest, "x") if weight < 0 else ("x", rest)
        step = _abstract("x", (("S", ("f", zero)), ("f", one)))
        steps.append(_abstract("f", step))
    for step in reversed(steps):
        body = body, step
    return _render((body, _list(outputs)))


def _profile_list(outputs: str) -> str:
    """Read once per input, advancing a Church pair only on one."""
    data = _list(outputs)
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
