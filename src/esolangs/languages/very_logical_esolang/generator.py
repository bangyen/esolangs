"""Very logical esolang Boolean program generator: a ``?`` tree with shared subtrees.

Each node is ``? one zero`` over its halves, or ``W ? X`` when both are
``X``; leaves are bare ``1``/``0``, and the whole tree is applied to ``I``,
which every selected half passes on until a leaf prints with it.  A
subtree that appears more than once is bound once, at its immediate
dominator, as ``([x] body) X``.  The basis has no K, so ``[x]`` uses only
``B``, ``C``, ``I`` and ``W (G a b)`` for both sides; ``x`` occurs in its
body, and the ``?`` that drops a branch drops its copy.

An ignored input is ``?II X``, which reads a bit and continues as X: 3
atoms against ``W ? X``'s 8 (n=8 x1 179 -> 87 chars).
An ignored last input is read after the leaf instead, by a trailing
``? I I`` that every leaf ``O b`` runs before printing.

A dense table instead stores its entries once (:func:`lookup`), and a
symmetric one its outputs by one-count (:func:`counted`).

Size:
    Linear in T = 2^n: the plain tree is 4T - 1 chars and races every
    binding depth; the lookup's T + 283 plus its numeral wins from n=8.
    A counted window over m inputs is m + 507 plus its numeral, from m=9;
    a window by two runs of six 1,236 chars against 4,415 (:func:`classed`).
    n=8 parity: 391 chars; n=16 parity: 724 chars.

Decisions:
    Unlambda syntax, 2 chars an atom less one; CC syntax's parentheses cost
    7T - 5 on the plain tree with ``1I`` leaves.  Binding every repeated
    subtree at the root lengthened random n=8 tables to 30,025 chars.
"""

from __future__ import annotations

from functools import cache

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.lookup import counted_outputs
from esolangs.generation.projection import (
    essential_inputs,
    interchangeable_runs,
    read_at,
)
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: A term: an atom, a bound variable (an int), or an application.
type _Term = str | int | tuple[_Term, _Term]

#: ``B x y z = x (y z)``, the page's derivation.
_B: _Term = ("C", (("G", ("C", "C")), ("G", "I")))
#: ``W f x = f x x``: C (G (C (L I)) (C C)).
_W: _Term = ("C", (("G", ("C", ("L", "I"))), ("C", "C")))


#: Reads one bit and continues as its argument: ``O b Q = Q (b Q)`` reads,
#: then ``b`` prints and leaves ``Q``, a normal form.
_SKIP: _Term = (("?", "I"), "I")


class _Abstraction:
    """Bracket abstraction that climbs from a variable's occurrences.

    Free-variable sets hold every bound subtree near the root, so keeping
    them costs the bindings squared.
    """

    def __init__(self) -> None:
        self._parent: dict[int, tuple[_Term, _Term]] = {}
        self._holders: dict[int, dict[int, tuple[_Term, _Term]]] = {}
        self._atoms: dict[int, tuple[_Term, int]] = {}

    def atoms(self, term: _Term) -> int:
        """Return the atom count of ``term``, iteratively."""
        todo = [term]
        while todo:
            t = todo[-1]
            if id(t) in self._atoms:
                todo.pop()
            elif not isinstance(t, tuple):
                self._atoms[id(t)] = (t, 1)
                todo.pop()
            elif id(t[0]) in self._atoms and id(t[1]) in self._atoms:
                count = self._atoms[id(t[0])][1] + self._atoms[id(t[1])][1]
                self._atoms[id(t)] = (t, count)
                todo.pop()
            else:
                todo.extend((t[0], t[1]))
        return self._atoms[id(term)][1]

    def join(self, fun: _Term, arg: _Term) -> _Term:
        """Return ``(fun, arg)``, recording it as the parent of both."""
        node = (fun, arg)
        for child in node:
            if isinstance(child, int):
                self._holders.setdefault(child, {})[id(node)] = node
            elif isinstance(child, tuple):
                self._parent[id(child)] = node
        return node

    def _above(self, x: int, term: _Term) -> set[int]:
        """Return the ids of the applications in ``term`` containing ``x``."""
        above: set[int] = set()
        for holder in self._holders[x].values():
            node = holder
            while id(node) not in above:
                above.add(id(node))
                if node is term:
                    break
                node = self._parent[id(node)]
        return above

    def abstract(self, x: int, term: _Term) -> _Term:
        """Return ``[x] term``; ``x`` must occur in ``term``.

        Every application must come from :meth:`join`, and one holding a
        variable must be used once.  Iterative: a let chain nests deeper than
        Python's recursion limit.
        """
        above = self._above(x, term)
        join = self.join
        done: list[_Term] = []
        todo: list[tuple[_Term, str]] = [(term, "")]
        while todo:
            t, rule = todo.pop()
            if rule == "W":
                arg, fun = done.pop(), done.pop()
                done.append(join(_W, join(join("G", fun), arg)))
            elif rule == "C":
                assert isinstance(t, tuple)
                done.append(join(join("C", done.pop()), t[1]))
            elif rule == "B":
                assert isinstance(t, tuple)
                done.append(join(join(_B, t[0]), done.pop()))
            elif t == x:
                done.append("I")
            else:
                assert isinstance(t, tuple)
                fun, arg = t
                for child in t:
                    if isinstance(child, int):
                        self._holders[child].pop(id(t), None)
                in_fun = fun == x or id(fun) in above
                in_arg = arg == x or id(arg) in above
                if in_fun and in_arg:
                    todo.extend(((t, "W"), (arg, ""), (fun, "")))
                elif in_fun:
                    todo.extend(((t, "C"), (fun, "")))
                elif arg == x:
                    done.append(fun)
                else:
                    todo.extend(((t, "B"), (arg, "")))
        return done[0]


def _unlambda(term: _Term) -> str:
    """Return ``term`` in Unlambda syntax, iteratively."""
    out: list[str] = []
    todo = [term]
    while todo:
        t = todo.pop()
        if isinstance(t, tuple):
            out.append("`")
            todo.extend((t[1], t[0]))
        else:
            assert isinstance(t, str)
            out.append(t.lower())
    return "".join(out)


def _build(
    truth_table: str, depth_limit: int, cap: int, *, skip: bool = False
) -> str | None:
    """Bind each repeated subtree above ``depth_limit`` at its immediate dominator.

    With ``skip``, a last input the table ignores is read after the leaf:
    leaves are ``O b`` over ``truth_table`` without that input.  Return
    ``None`` once a subtree's term reaches ``cap`` atoms.
    """
    ids = subtree_ids(truth_table)
    n = len(ids) - 1
    children: dict[tuple[int, int], tuple[tuple[int, int], tuple[int, int]]] = {}
    parents: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for d in range(n):
        for k, node in enumerate(ids[d]):
            if (d, node) in children:
                continue
            pair = (d + 1, ids[d + 1][2 * k]), (d + 1, ids[d + 1][2 * k + 1])
            children[(d, node)] = pair
            for child in pair:
                parents.setdefault(child, []).append((d, node))
    leaf = {node: truth_table[row] for row, node in enumerate(ids[n])}
    root: tuple[int, int] = (0, ids[0][0])
    # Immediate dominators, level by level: the parents' common dominator.
    idom: dict[tuple[int, int], tuple[int, int]] = {}
    height: dict[tuple[int, int], int] = {root: 0}
    for d in range(1, n):
        for node in dict.fromkeys(ids[d]):
            v = (d, node)
            ups = parents[v]
            dom = ups[0]
            for up in ups[1:]:
                other = up
                while dom != other:
                    if height[dom] >= height[other]:
                        dom = idom[dom]
                    else:
                        other = idom[other]
            idom[v] = dom
            height[v] = height[dom] + 1
    bound = {
        v: i
        for i, v in enumerate(
            v for v, ups in parents.items() if len(ups) > 1 and v[0] < depth_limit
        )
    }
    lets: dict[tuple[int, int], list[tuple[int, int]]] = {}
    for v in bound:
        lets.setdefault(idom[v], []).append(v)
    ab = _Abstraction()
    made: dict[tuple[int, int], _Term] = {}

    def ref(v: tuple[int, int]) -> _Term:
        return bound[v] if v in bound else made[v]

    for d in range(n, -1, -1):
        for node in dict.fromkeys(ids[d]):
            v = (d, node)
            if d == n:
                made[v] = ("O", leaf[node]) if skip else leaf[node]
                continue
            zero, one = children[v]
            term = ab.join(ab.join("?", ref(one)), ref(zero))
            # ?II X is 3 + |X| atoms against 1 + 2|X|.
            if zero == one and ab.atoms(ref(one)) > 2:
                # An ignored input: ?II X = ? X X reads and keeps one X.
                term = ab.join(_SKIP, ref(one))
            for u in sorted(lets.get(v, ()), key=lambda u: u[0]):
                term = ab.join(ab.abstract(bound[u], term), made[u])
                # A let chain at one dominator costs its length per binding.
                if ab.atoms(term) >= cap:
                    return None
            made[v] = term
    return _unlambda((made[root], _SKIP if skip else "I"))


def _limits(truth_table: str) -> list[int]:
    """Return each depth limit that binds a subtree the one before does not."""
    levels = [len(set(row)) for row in subtree_ids(truth_table)]
    return [d + 1 for d in range(1, len(levels) - 1) if levels[d] < 2 * levels[d - 1]]


def very_logical_esolang(truth_table: str) -> str:
    """Return a program printing ``truth_table[row]`` for each input row."""
    _validate_truth_table(truth_table)
    n = len(truth_table).bit_length() - 1
    best = _build(truth_table, 0, 1 << (n + 2))
    assert best is not None
    races = [(truth_table, limit, False) for limit in _limits(truth_table)]
    pairs = truth_table[::2]
    if n >= 2 and pairs == truth_table[1::2]:
        races += [(pairs, limit, True) for limit in (0, *_limits(pairs))]
    for table, limit, skip in races:
        built = _build(table, limit, (len(best) + 1) // 2, skip=skip)
        if built is not None and len(built) < len(best):
            best = built
    if len(set(truth_table)) > 1:
        best = min(best, lookup(truth_table), key=len)
        if (window := counted(truth_table)) is not None:
            best = min(best, window, key=len)
        if (window := classed(truth_table)) is not None:
            best = min(best, window, key=len)
    return best


#: CC spellings of λI terms (each variable used, as the basis has no K),
#: by the bracket abstraction above with ``B`` and ``W`` written out.
_CC_B = "C(G(CC)(GI))"
_CC_W = "C(G(C(LI))(CC))"
#: ``STEP k p s = k (DBL p) (p (λu. p (λv. ? v u) s) s)``: from the
#: absorber ``p = P_m`` (``P_m k f x_1..x_m = k (f x_1..x_m)``, ``P_1 = B``,
#: ``DBL p k f = p (λg. p k g) f``) and the selector s it builds ``P_2m``
#: and the next selector, which packs each half of its entries into a
#: closure and reads between them.
_STEP = (
    "C(G(CC)(GI))(C(G(C(LI))(CC)))(C(C(G(CC)(GI))G(C(G(CC)(GI))(C(G(CC)(GI))"
    "(C(G(CC)(GI))))(C(C(G(CC)(GI)))(C(G(C(LI))(CC))(G(C(G(CC)(GI)))I)))))"
    "(C(G(CC)(GI))(C(G(C(LI))(CC)))(C(C(G(CC)(GI))G(C(G(C(LI))(CC))(G(C(G(CC)"
    "(GI)))(C(G(CC)(GI))C(C(C(G(CC)(GI)))(C?))))))I)))"
)
#: ``FINAL p s = p I s``: the last absorber takes every entry and hands them
#: to the selector, so nothing is dropped.
_FINAL = "CII"
#: ``IGN k p s = k p (p (? I I) s)``: an ignored input's level reads its
#: bit and passes the selector on.
_IGNORE = (
    "C(G(CC)(GI))(C(G(C(LI))(CC)))(C(C(G(CC)(GI))G(C(G(CC)(GI))(C(G(CC)(GI)))))"
    "(CI(?II)))"
)
#: Church successor ``λm f x. f (m f x)``; ``2 = W B``.
_SUCC = "C(G(CC)(GI))(C(G(C(LI))(CC)))(G(C(G(CC)(GI))))"
_TWO = f"{_CC_W}({_CC_B})"


def _app(fun: str, arg: str) -> str:
    """CC juxtaposition, parenthesizing a compound argument."""
    return fun + (arg if len(arg) == 1 else f"({arg})")


@cache
def _numeral(count: int) -> str:
    """The shortest Church numeral ``count`` >= 1 from ``I`` and ``2 = W B``.

    By successor, product ``B a b`` and power ``a b = b^a``, bottom up: no
    step shrinks a value, so each value draws on smaller ones only (n=8:
    105 chars as ``B 2 (2 2)``, against 284 by successors and doubling).
    """
    best = ["", "I"]
    for value in range(2, count + 1):
        found = [_app(_SUCC, best[value - 1])] + [_TWO] * (value == 2)
        for a in range(2, value):
            if value % a == 0 and value // a > 1:
                found.append(_app(_app(_CC_B, best[a]), best[value // a]))
            b = 2
            while b**a < value:
                b += 1
            if b**a == value:
                found.append(_app(best[a], best[b]))
        best.append(min(found, key=len))
    return best[count]


def lookup(truth_table: str) -> str:
    """Pack the stored entries into closures a level at a time, reading each.

    CC syntax ``N STEP FINAL B I`` then the entries over the essential
    inputs, ``1``/``0`` one char each: the numeral N iterates
    :data:`_STEP` from the absorber ``B`` and the selector ``I``, so the
    result takes every entry, packs each half into a closure and reads
    with ``? v u``; the chosen bare entry prints.  An ignored input before
    the first essential one is read by a ``?II`` prefix, one after the
    last by a ``(?II)`` the printed entry continues as.  Between them the
    levels, input 0 innermost, are abstracted over STEP: C for a t-free
    rest, ``W (G N rest)`` for a later run, B for :data:`_IGNORE`.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    entries = read_at(truth_table, kept, n)
    first, last = kept[0], kept[-1]
    chain, i = _FINAL, first
    while i <= last:
        run = i
        while i in kept:
            i += 1
        numeral = _numeral(i - run)
        if chain == _FINAL:
            chain = _app(_app("C", numeral), chain)
        else:
            chain = _app(_CC_W, _app(_app("G", numeral), chain))
        while i <= last and i not in kept:
            chain, i = _app(_app(_CC_B, _IGNORE), chain), i + 1
    head = (
        _app(_app(_numeral(n), _STEP), _FINAL) if len(kept) == n else _app(chain, _STEP)
    )
    return f"{'?II' * first}{head}({_CC_B})I{entries}{'(?II)' * (n - 1 - last)}"


#: The counted window's selector, by the bracket abstraction above:
#: ``SEL d s e = d FIN s (s e)`` with ``FIN b a e = ? (b e) a``.  Here
#: ``d = D_j``, ``D_j k g f x_1..x_j = k (g x_1..x_j) (f x_1..x_j)`` and
#: ``D_0 = I``, so a selector s of j + 1 entries gives one of j + 2:
#: ``? (s e_1..e_j+1) (s e_0..e_j)``.
_WINDOW = (
    "C(G(CC)(GI))(C(G(C(LI))(CC)))(C(C(G(CC)(GI))G(C(G(CC)(GI))(C(G(CC)(GI)"
    ")(C(G(CC)(GI))))(CI(C(G(CC)(GI))C(C(G(CC)(GI))?)))))I)"
)
#: ``STEP k d s = k (NEXT d) (SEL d s)``, ``NEXT d k g f x = d k (g x) (f x)``.
_WINDOW_STEP = (
    "C(G(CC)(GI))(C(G(C(LI))(CC)))(C(C(G(CC)(GI))G(C(G(CC)(GI))(C(G(CC)(GI)"
    ")(C(G(CC)(GI))))(C(C(G(CC)(GI)))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI)"
    ")(C(G(CC)(GI))(C(G(C(LI))(CC))))))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(G"
    "I))G))(C(G(CC)(GI))(C(G(CC)(GI)))))))))(C(G(CC)(GI))(C(G(C(LI))(CC)))("
    "C(C(G(CC)(GI))G(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI))))(CI(C(G(CC)(GI"
    "))C(C(G(CC)(GI))?)))))I)))"
)


def counted(truth_table: str) -> str | None:
    """Keep a window of the outputs by one-count, a read dropping one end.

    For a table symmetric in a run of adjacent essential inputs: CC syntax
    ``N STEP SEL I I`` then the m + 1 outputs, ``1``/``0`` a char each.  The
    basis erases only by ``?``, so a 1 read drops the lowest output left
    and a 0 the highest; the last one prints.  N = m - 1 iterates
    :data:`_WINDOW_STEP` from ``D_0`` and the one-entry selector, both
    ``I``, and :data:`_WINDOW` ends it.  Ignored inputs before and after
    the run are read as in :func:`lookup`.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if len(kept) < 2 or kept[-1] - kept[0] != len(kept) - 1:
        return None
    outputs = counted_outputs(read_at(truth_table, kept, n), len(kept))
    if outputs is None:
        return None
    head = _app(_app(_numeral(len(kept) - 1), _WINDOW_STEP), _WINDOW)
    return f"{'?II' * kept[0]}{head}II{outputs}{'(?II)' * (n - 1 - kept[-1])}"


#: ``RUN w n s = n (STEP w) (SEL w) I s`` by the bracket abstraction above:
#: n + 1 reads of weight w over the selector s.  ``P = w B`` applies through w
#: arguments, ``SEL w d s = P (d (λb a. P (C ? a) b) s) s`` and ``STEP w k d s
#: = k (w NEXT d) (SEL w d s)``.  d shares the entries both ends keep, so it
#: starts from ``D_0 = I`` when s takes exactly w of them.
_RUN = (
    "C(G(C(LI))(CC))(G(C(C(G(CC)(GI))C(C(G(CC)(GI))(C(G(CC)(GI))C)(C(G(CC)(G"
    "I))(C(G(C(LI))(CC)))(C(C(G(CC)(GI))G(C(G(CC)(GI))(C(G(CC)(GI))C)(C(G(CC"
    ")(GI))(C(G(CC)(GI))(CI))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(C(L"
    "I))(CC)))))(C(G(CC)(GI))C(C(G(CC)(GI))(C(G(CC)(GI))G)(C(G(CC)(GI))(C(G("
    "CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI)))))(C(G(CC)(GI))(C(C(G(CC)(GI))))(CI("
    "C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(C(LI))(CC))))))"
    "(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI))G))(C(G(CC)(GI))(C(G(CC)(GI)))))"
    "))))))))))I))))I)(C(G(CC)(GI))(C(G(CC)(GI))(C(G(CC)(GI))(C(G(C(LI))(CC)"
    ")))(C(C(G(CC)(GI))C(C(G(CC)(GI))(C(G(CC)(GI))G)(C(G(C(LI))(CC))(G(C(G(C"
    "C)(GI))(C(G(CC)(GI)))(C(G(CC)(GI))))(C(G(CC)(GI))(CI)(C(G(CC)(GI))C(C(C"
    "(G(CC)(GI)))(C?))))))))I))(CI(C(G(CC)(GI))))))"
)


def classed(truth_table: str) -> str | None:
    """Keep a window of the outputs by a count a run, a read dropping w at one end.

    The runs of interchangeable neighbours are mixed-radix digits, the last
    input's the lowest: a read in a run of weight w drops the w lowest
    outputs left for a 1 and the w highest for a 0.  Dropping both ends of a
    window under 2w would erase the middle, which this basis cannot, so
    scattered classes stay out, and so does a run of one, whose n is 0.
    """
    n = _validate_truth_table(truth_table)
    kept = essential_inputs(truth_table, n)
    if len(kept) < 4 or kept[-1] - kept[0] != len(kept) - 1:
        return None
    table = read_at(truth_table, kept, n)
    runs = interchangeable_runs(table)
    if len(runs) < 2 or min(runs) < 2:
        return None
    # ``chain`` abstracts the runs over RUN, which they share.
    chain, weight, rows = "I", 1, [0]
    for place, run in enumerate(runs):
        read = f"C({_app('CI', _numeral(weight))})({_numeral(run - 1)})"
        chain = f"{_CC_W}(G({read})({chain}))" if place else f"C({read})I"
        weight *= run + 1
    shift = 0
    for run in runs:
        rows = [
            row | ((1 << ones) - 1) << shift for ones in range(run + 1) for row in rows
        ]
        shift += run
    outputs = "".join(table[row] for row in rows)
    return f"{'?II' * kept[0]}{chain}({_RUN}){outputs}{'(?II)' * (n - 1 - kept[-1])}"


def very_logical_esolang_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return very_logical_esolang(request.table)
