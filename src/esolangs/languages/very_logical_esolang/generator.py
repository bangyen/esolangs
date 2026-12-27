"""Very logical esolang Boolean program generator: a ``?`` tree with shared subtrees.

Each node is ``? one zero`` over its halves, or ``W ? X`` when both are
``X``; leaves are bare ``1``/``0``, and the whole tree is applied to ``I``,
which every selected half passes on until a leaf prints with it.  A
subtree that appears more than once is bound once, at its immediate
dominator, as ``([x] body) X``.  The basis has no K, so ``[x]`` uses only
``B``, ``C``, ``I`` and ``W (G a b)`` for both sides; ``x`` occurs in its
body, and the ``?`` that drops a branch drops its copy.

An ignored input is ``?II X``, which reads a bit and continues as X: 3
atoms against ``W ? X``'s 8 (n=8 x1 173 -> 81 chars).  A leaf may also be one of
four atoms for two rows, which reads the last input itself (:data:`_ENTRIES`).
A dense table instead stores its entries once (:func:`lookup`).  A state machine
is walked where shorter (:func:`walk`): two adjacent ones at n=12, 267 chars
(first figure measured 2026-12-26, second 2026-12-27).

Size:
    Linear in T = 2^n: the plain tree is 2T + 9 chars and races every
    binding depth; the lookup's T/2 + 3n + 169 wins from n=7.
    n=8 parity: 190 chars; n=16 parity: 214 chars.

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
from esolangs.generation.projection import read_at, readings
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

#: A term: an atom, a bound variable (an int), or an application.
type _Term = str | int | tuple[_Term, _Term]
#: The number of each subtree, a level at a time.
type _Levels = tuple[tuple[int, ...], ...]

#: ``B x y z w = x (y z) w``: O C G C, 4 atoms against the page's derivation
#: C (G (CC) (GI))'s 6, as O C G = G (C G) and C G y (C x) = G (C x) y.  Every
#: B here is applied past its third argument (benchmark 0.811, 2026-12-27).
_B: _Term = ((("O", "C"), "G"), "C")
#: ``W f x = f x x``: C (G (C (L I)) (C C)).
_W: _Term = ("C", (("G", ("C", ("L", "I"))), ("C", "C")))


#: Reads one bit and continues as its argument.
_SKIP: _Term = (("?", "I"), "I")


#: What two rows store, the last input's 0 first, and the terms after it, which it
#: heads.  With ``r x y`` a read that keeps ``x`` on 1, they go to
#:   I: r C C 1 0 ?, and C 1 0 ? prints 1,
#:   O: C (r C C) 1 0 ? = r C C 0 1 ?, which prints 0,
#:   L: r C (C C) 1 0 ?, and C C 1 0 ? = C 0 1 ? prints 0,
#:   ?: C 1 0 ? on 0 and on 1 ? C 1 0 ?, a read past the end, so I 0 ?.
#: The ``C`` at the end completes one read past the end, dropping the other bit.
_ENTRIES = {"00": "O", "11": "I", "01": "L", "10": "?"}
_READS: tuple[_Term, ...] = ("?", "C"), "C", "1", "0", "?", "C"


def _paired(rows: str) -> str:
    """Return the entry of every two ``rows``."""
    return "".join(_ENTRIES[rows[at : at + 2]] for at in range(0, len(rows), 2))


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
                if fun == "I":
                    done.append(join("O", arg))
                elif arg == "I":
                    done.append(join(_W, fun))
                else:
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
    ids: _Levels,
    leaves: str,
    after: tuple[_Term, ...],
    depth_limit: int,
    cap: int,
) -> str | None:
    """Bind each repeated subtree above ``depth_limit`` at its immediate dominator.

    ``ids`` numbers the subtrees a level at a time, down to ``leaves``.  The tree is
    applied to ``after``, which the leaf picked then heads.
    Return ``None`` once a subtree's term reaches ``cap`` atoms.
    """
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
    leaf = {node: leaves[row] for row, node in enumerate(ids[n])}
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
                made[v] = leaf[node]
                continue
            zero, one = children[v]
            term = _node(ab, ref(one), ref(zero))
            for u in sorted(lets.get(v, ()), key=lambda u: u[0]):
                term = ab.join(ab.abstract(bound[u], term), made[u])
                # A let chain at one dominator costs its length per binding.
                if ab.atoms(term) >= cap:
                    return None
            made[v] = term
    whole = made[root]
    for term in after:
        whole = whole, term
    return _unlambda(whole)


def _two_rows(ids: _Levels) -> list[tuple[_Levels, str, tuple[_Term, ...]]]:
    """Return what :func:`_build` takes for the tree with two rows a leaf."""
    rows = "".join(map(str, ids[-1]))
    return [(ids[:-1], _paired(rows), _READS)]


def _limits(ids: _Levels) -> list[int]:
    """Return each depth limit that binds a subtree the one before does not."""
    levels = [len(set(row)) for row in ids]
    return [d + 1 for d in range(1, len(levels) - 1) if levels[d] < 2 * levels[d - 1]]


def very_logical_esolang(truth_table: str) -> str:
    """Return a program printing ``truth_table[row]`` for each input row."""
    n = _validate_truth_table(truth_table)
    ids = subtree_ids(truth_table)
    best = _build(ids, truth_table, ("I",), 0, 2 * len(truth_table) + 2)
    assert best is not None
    for levels, leaves, after in ((ids, truth_table, ("I",)), *_two_rows(ids)):
        for limit in (0, *_limits(levels)):
            built = _build(levels, leaves, after, limit, (len(best) + 1) // 2)
            if built is not None and len(built) < len(best):
                best = built
    if len(set(truth_table)) > 1:
        lookups = (lookup(truth_table, kept, n) for kept in readings(truth_table, n))
        best = min(best, *lookups, key=len)
        best = min(best, walk(truth_table, len(best)) or best, key=len)
    return best


#: CC spellings of λI terms (each variable used, as the basis has no K),
#: by the bracket abstraction above with ``B`` written out.
_CC_B = "OCGC"
#: ``FINAL p s = p I s``: the last absorber takes every entry and hands them
#: to the selector, so nothing is dropped.
_FINAL = "CII"


@cache
def _step() -> str:
    """``STEP k p s = k (DBL p) (p (u -> p (v -> ? v u) s) s)``.

    From the absorber ``p = P_m`` (``P_m k f x_1..x_m = k (f x_1..x_m)``,
    ``P_1 = B``, ``DBL p k = p (p k)``) and the selector s it builds ``P_2m``
    and the next selector, which packs each half of its entries into a
    closure and reads between them.
    """

    def step(app: _Join, bind: _Bind) -> _Term:
        second = bind(3, app(1, bind(4, app("?", 4, 3)), 2))
        return app(0, bind(5, app(1, app(1, 5))), app(1, second, 2))

    return _close(step, 3)


@cache
def _ignore() -> str:
    """``IGN k p s = k p (p (? I I) s)``: a level reads its bit and keeps ``s``."""
    return _close(lambda app, _: app(0, 1, app(1, _SKIP, 2)), 3)


def _app(fun: str, arg: str) -> str:
    """CC juxtaposition, parenthesizing a compound argument."""
    return fun + (arg if len(arg) == 1 else f"({arg})")


def _times(count: int, term: str) -> str:
    """Return ``f -> f (.. (term f))``, ``count`` of ``f``, as ``O m f = f (m f)``."""
    return "O(" * (count - 1) + (_app("O", term) if count else term) + ")" * (count - 1)


@cache
def _erase() -> str:
    """``a b = a (? b b)``: ``a``, then a read past the input's end drops ``b``."""
    return _close(lambda app, _: app(0, app("?", 1, 1)), 2)


def lookup(truth_table: str, kept: list[int], n: int) -> str:
    """Pack the stored entries into closures a level at a time, reading each.

    CC syntax ``CHAIN STEP B I``, then an entry for every two rows of the inputs
    that count, then :data:`_READS`, by which the entry reads the last input.
    If that is ignored, an entry for every row, then the reads it is behind.
    CHAIN applies :func:`_step` once a level to :data:`_FINAL` (:func:`_times`),
    then to the absorber ``B`` and the selector ``I``, so the result takes every
    entry, packs each half into a closure and reads with ``? v u``.  An ignored
    input before the first that counts is read by a ``?II`` prefix, one after it is
    a level of :func:`_ignore`.  Input 0 is the innermost level.
    """
    rows = read_at(truth_table, kept, n)
    if kept[-1] == n - 1:
        levels, end = kept[:-1], n - 1
        entries, terms = _paired(rows), _READS
    else:
        # I or C picks from ``1 0`` behind the reads of the ignored last inputs.
        levels, end = kept, kept[-1] + 1
        entries = rows.translate(str.maketrans("01", "CI"))
        behind: _Term = (("?", "C"), "C")
        for _ in range(n - 1 - end):
            behind = (_SKIP, behind)
        terms = (behind, *_READS[2:])
    reads = "".join(_app("", _cc(term)) for term in terms)
    first = kept[0]
    if not levels:
        return f"{'?II' * first}{entries}{reads}"
    chain, i = _app("CI", _FINAL), first
    while i < end:
        run = i
        while i in levels:
            i += 1
        # The first of the last run takes FINAL itself.
        chain = _times(i - run - (run == first), chain)
        while i < end and i not in levels:
            chain, i = _app(_app(_CC_B, _ignore()), chain), i + 1
    return f"{'?II' * first}{_app(chain, _step())}({_CC_B})I{entries}{reads}"


def _cc(term: _Term) -> str:
    """Return a closed ``term`` in CC syntax; an atom may be CC text itself."""
    if isinstance(term, tuple):
        return _app(_cc(term[0]), _cc(term[1]))
    assert isinstance(term, str)
    return term


type _Join = Callable[..., _Term]
type _Bind = Callable[[int, _Term], _Term]


def _close(build: Callable[[_Join, _Bind], _Term], names: int) -> str:
    """Return ``build(app, bind)`` over variables ``0..names - 1`` abstracted, as CC."""
    ab = _Abstraction()

    def app(*terms: _Term) -> _Term:
        term = terms[0]
        for arg in terms[1:]:
            term = ab.join(term, arg)
        return term

    term = build(app, ab.abstract)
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
    """Walk a state machine, a state a selector of entries.

    CC syntax ``CHAIN STEP start``, CHAIN applying STEP an input to BASE.
    ``STEP r s = ? (s r one..) (s r zero..)`` reads a bit, and the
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
    step = _close(lambda app, _: app("?", app(1, 0, *one), app(1, 0, *zero)), 2)
    last = _close(lambda app, _: app(0, _erase(), "1", "0"), 1)
    base = _close(
        lambda app, _: app(0, last, *["CI"[bool(a)] for a in found.answers]), 1
    )
    return _app(_app(_times(n - 1, _app("CI", base)), step), _selector(found.start))


def very_logical_esolang_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return very_logical_esolang(request.table)
