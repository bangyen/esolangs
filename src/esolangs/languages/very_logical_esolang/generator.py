"""Very logical esolang Boolean program generator: a ``?`` tree with shared subtrees.

Each node is ``? one zero`` over its halves, or ``W ? X`` when both are
``X``; leaves are bare ``1``/``0``, and the whole tree is applied to ``I``,
which every selected half passes on until a leaf prints with it.  A
subtree that appears more than once is bound once, at its immediate
dominator, as ``([x] body) X``.  The basis has no K, so ``[x]`` uses only
``B``, ``C``, ``I`` and ``W (G a b)`` for both sides; ``x`` occurs in its
body, and the ``?`` that drops a branch drops its copy.

An ignored input is ``?II X``, which reads a bit and continues as X: 3
atoms against ``W ? X``'s 8 (n=8 x1 179 -> 87 chars).  An ignored last input is
read once behind the leaf instead, each ``O b`` there reading before it prints.
A dense table instead stores its entries once (:func:`lookup`).  A state machine
is walked where shorter (:func:`walk`): two adjacent ones at n=12, 1,329 -> 554
chars.

Size:
    Linear in T = 2^n: the plain tree is 4T - 1 chars and races every
    binding depth; the lookup's T + 283 plus its numeral wins from n=8.
    n=8 parity: 362 chars; n=16 parity: 407 chars.

Decisions:
    Unlambda syntax, 2 chars an atom less one; CC syntax's parentheses cost
    7T - 5 on the plain tree with ``1I`` leaves.  Binding every repeated
    subtree at the root lengthened random n=8 tables to 30,025 chars.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import cache
from math import isqrt

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
from esolangs.generation.machine import STATES, machine
from esolangs.generation.projection import essential_inputs, read_at
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: A term: an atom, a bound variable (an int), or an application.
type _Term = str | int | tuple[_Term, _Term]

#: ``B x y z = x (y z)``, the page's derivation.
_B: _Term = ("C", (("G", ("C", "C")), ("G", "I")))
#: ``W f x = f x x``: C (G (C (L I)) (C C)).
_W: _Term = ("C", (("G", ("C", ("L", "I"))), ("C", "C")))


#: Reads one bit and continues as its argument.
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


def _same(one: _Term, zero: _Term) -> bool:
    """Say whether an input's halves agree, so that it is read past."""
    return one == zero


def _node(ab: _Abstraction, one: _Term, zero: _Term) -> _Term:
    """Return the read of a bit that picks ``one`` or ``zero``."""
    # An ignored input: ?II X = ? X X reads and keeps one X, in 3 + |X| atoms
    # against 1 + 2|X|.
    if _same(one, zero) and ab.atoms(one) > 2:
        return ab.join(_SKIP, one)
    return ab.join(ab.join("?", one), zero)


def _build(
    truth_table: str, depth_limit: int, cap: int, *, skip: bool = False
) -> str | None:
    """Bind each repeated subtree above ``depth_limit`` at its immediate dominator.

    With ``skip`` each leaf ``O b`` reads one more input before it prints.
    Return ``None`` once a subtree's term reaches ``cap`` atoms.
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
            term = _node(ab, ref(one), ref(zero))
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
    if n > 1 and _same(pairs, truth_table[1::2]):
        races += [(pairs, limit, True) for limit in (0, *_limits(pairs))]
    for table, limit, skip in races:
        built = _build(table, limit, (len(best) + 1) // 2, skip=skip)
        if built is not None and len(built) < len(best):
            best = built
    if len(set(truth_table)) > 1:
        best = min(best, lookup(truth_table), key=len)
        best = min(best, walk(truth_table, len(best)) or best, key=len)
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
#: Church successor ``λm f x. f (m f x)``.
_SUCC = "C(G(CC)(GI))(C(G(C(LI))(CC)))(G(C(G(CC)(GI))))"


def _app(fun: str, arg: str) -> str:
    """CC juxtaposition, parenthesizing a compound argument."""
    return fun + (arg if len(arg) == 1 else f"({arg})")


@cache
def _numeral(count: int) -> str:
    """The Church numeral ``count`` >= 1 by doubling, from ``I`` and ``2 = W B``."""
    if count < 3:
        return "I" if count == 1 else _app(_CC_W, _CC_B)
    twice = _app(_app(_CC_B, _numeral(2)), _numeral(count // 2))
    return _app(_SUCC, twice) if count % 2 else twice


def _stored(outputs: str, unread: int) -> str:
    """Spell the stored ``outputs``, the chosen one printing after ``unread`` reads.

    A bare ``1``/``0`` prints as it is chosen.  ``I``/``C`` instead picks from
    ``10`` behind the reads, and :func:`_erase` drops the bit not picked: left
    as an argument it would print too.
    """
    if not unread:
        return outputs
    picks = outputs.translate(str.maketrans("10", "IC"))
    return f"{picks}({'?II' * unread}({_erase()}))10"


@cache
def _erase() -> str:
    """``a b = a (? b b)``: ``a``, then a read past the input's end drops ``b``."""
    return _close(lambda app: app(0, app("?", 1, 1)), 2)


def lookup(truth_table: str) -> str:
    """Pack the stored entries into closures a level at a time, reading each.

    CC syntax ``N STEP FINAL B I`` then the entries over the essential
    inputs, ``1``/``0`` one char each: the numeral N iterates
    :data:`_STEP` from the absorber ``B`` and the selector ``I``, so the
    result takes every entry, packs each half into a closure and reads
    with ``? v u``; the chosen bare entry prints.  An ignored input before
    the first essential one is read by a ``?II`` prefix, one after the
    last before the entry prints (:func:`_stored`).  Between them the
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
    return f"{'?II' * first}{head}({_CC_B})I{_stored(entries, n - 1 - last)}"


def _cc(term: _Term) -> str:
    """Return a closed ``term`` in CC syntax; an atom may be CC text itself."""
    if isinstance(term, tuple):
        return _app(_cc(term[0]), _cc(term[1]))
    assert isinstance(term, str)
    return term


def _close(build: Callable[[Callable[..., _Term]], _Term], names: int) -> str:
    """Return ``build(app)`` over variables ``0..names - 1`` abstracted, as CC."""
    ab = _Abstraction()

    def app(*terms: _Term) -> _Term:
        term = terms[0]
        for arg in terms[1:]:
            term = ab.join(term, arg)
        return term

    term = build(app)
    for name in reversed(range(names)):
        term = ab.abstract(name, term)
    return _cc(term)


@cache
def _selector(skipped: int) -> str:
    """``s e_0 .. = e_skipped ..``, the ``skipped`` entries before it kept after it.

    ``C`` swaps the first two; ``B (B s) C`` skips one more than ``s``.
    """
    if skipped < 2:
        return "IC"[skipped]
    return _app(_app(_CC_B, _app(_CC_B, _selector(skipped - 1))), "C")


def walk(truth_table: str, beat: int) -> str | None:
    """Walk a state machine: ``N STEP BASE start``, a state a selector of entries.

    CC syntax.  ``STEP r s = ? (s r one..) (s r zero..)`` reads a bit, and the
    state ``s`` puts its next state behind ``r``, with the entries it passed over.
    The basis has no K, so these pile up as arguments.  ``BASE s`` has the answer
    state pick ``C`` or ``I``, which prints, and a last ``? s s`` at the end of
    input is ``I``.  None past ``beat`` characters or with more states than fit.
    """
    n = len(truth_table).bit_length() - 1
    # Two moves a state, each a selector: about 11 k^2 characters.
    found = machine(truth_table, min(STATES, isqrt(beat // 11) + 1))
    if found is None:
        return None
    # A move or an answer no row meets is any.
    zero, one = ([_selector(to or 0) for to in half] for half in found.moves)
    step = _close(lambda app: app("?", app(1, 0, *one), app(1, 0, *zero)), 2)
    last = _close(lambda app: app(0, _erase(), "1", "0"), 1)
    base = _close(lambda app: app(0, last, *["CI"[bool(a)] for a in found.answers]), 1)
    return _app(_app(_app(_numeral(n), step), base), _selector(found.start))


def very_logical_esolang_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return very_logical_esolang(request.table)
