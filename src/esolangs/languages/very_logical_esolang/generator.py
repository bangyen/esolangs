"""Very logical esolang Boolean program generator: a ``?`` tree with shared subtrees.

Each node is ``? one zero`` over its halves, or ``W ? X`` when both are
``X``; leaves are bare ``1``/``0``, and the whole tree is applied to ``I``,
which every selected half passes on until a leaf prints with it.  A
subtree that appears more than once is bound once, at its immediate
dominator, as ``([x] body) X``.  The basis has no K, so ``[x]`` uses only
``B``, ``C``, ``I`` and ``W (G a b)`` for both sides; ``x`` occurs in its
body, and the ``?`` that drops a branch drops its copy.

An ignored last input is read after the leaf instead, by a trailing
``? I I`` that every leaf ``O b`` runs before printing.

Size:
    Linear in T = 2^n: the plain tree is 4T - 1 chars and races every
    binding depth.  n=8 parity: 391 chars; n=16 parity: 1,095 chars.

Decisions:
    Unlambda syntax, 2 chars an atom less one; CC syntax's parentheses cost
    7T - 5 on the plain tree with ``1I`` leaves.  Binding every repeated
    subtree at the root lengthened random n=8 tables to 30,025 chars.
"""

from __future__ import annotations

from esolangs.generation.helpers import _validate_truth_table, subtree_ids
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
            # W ? X is 8 + |X| atoms against 1 + 2|X|.
            if zero == one and ab.atoms(ref(one)) > 7:
                # An ignored input: W ? X = ? X X reads and keeps one X.
                term = ab.join((_W, "?"), ref(one))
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
    return best


def very_logical_esolang_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return very_logical_esolang(request.table)
