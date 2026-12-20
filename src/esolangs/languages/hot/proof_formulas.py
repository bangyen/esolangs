"""Hot rewrites and workspace for the shared and lookup routes, exact per program.

:func:`~esolangs.languages.hot.generator._shared` applies the root's read
to every level's list at once, so its spine starts ``A A 0`` with more than
the tree's two branches after it.  Rows that reach the same subtable hold
the same expression from then on, so walking the states between reads
(:func:`~esolangs.generation.reachable.worst_run`) prices every row: K is
the longest run and W the largest expression, at ``hot-v1``'s 8 bits an
atom, plus 3 + bl(n) for the stream's flags and cursor.  The same walk
prices a :func:`~esolangs.languages.hot.generator.lookup` program, whose
S-copied selectors count unfolded.  Any other route has neither.
"""

from collections.abc import Callable
from functools import cache
from itertools import combinations

from esolangs.generation.reachable import worst_run
from esolangs.languages.hot.generator import _group, _select
from esolangs.languages.hot.interpreter import _Machine, _prepare_source
from esolangs.runtime.combinators import Term
from esolangs.runtime.io import ScriptedIO


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: the shared or lookup route's most rewrites, zero for the rest."""
    return {"K": _walk(n, program)[0]}


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """W: the most bits; zero for a tree through n = 6, whose form is attained."""
    atoms = _walk(n, program, trees=n > 6)[1]
    return {"W": 8 * atoms + 3 + n.bit_length() if atoms else 0}


def _shared(program: str) -> bool:
    head, args = _prepare_source(program)
    spine = 0
    while args is not None and spine < 6:
        if spine == 0 and args[0] != "A":
            return False
        spine, args = spine + 1, args[1]
    return head == "A" and spine > 4


@cache
def _walk(n: int, program: str, *, trees: bool = False) -> tuple[int, int]:
    if not (trees or _shared(program) or program.startswith("D")):
        return 0, 0
    sizes: dict[int, tuple[Term, int]] = {}

    def atoms(term: Term) -> int:
        if isinstance(term, str):
            return 1
        hit = sizes.get(id(term))
        if hit is None or hit[0] is not term:
            hit = sizes[id(term)] = term, atoms(term[0]) + atoms(term[1])
        return hit[1]

    def expression(machine: _Machine) -> int:
        head, args = machine.state
        total = atoms(head)
        while args is not None:
            total, args = total + atoms(args[0]), args[1]
        return total

    return worst_run(
        lambda bits: _Machine(program, ScriptedIO("".join(map(str, bits)))),
        lambda machine: machine.io.progress(),
        expression,
        n,
    )


def scaling_terms(n: int, _program: str) -> dict[str, int]:
    """U: the largest min(tree, shared ceiling) over defect counts D.

    A table whose tree saves s has at most D = s//6 equal-halves nodes
    (each saves 5*2^k-4 >= 6 beyond its kept child), so its tree is at
    most 10T-7-6D.  A subtree without one is parity or its complement and
    a first occurrence is never a folded copy, so a level holds at most
    2 + D subtables and at most 10 quads (a one-defect quad has 8 shapes);
    :func:`_ceiling` prices the shared route over every such width profile.
    """
    tree, best = 10 * 2**n - 7, 0
    for d in range(2**n):
        if tree - 6 * d <= best:
            break
        best = max(best, min(tree - 6 * d, _defect_ceiling(n, d)))
    return {"U": best}


@cache
def _defect_ceiling(n: int, d: int) -> int:
    """The shared route's ceiling over tables with at most d defects.

    An equal node above the quads saves at least 36, leaving four defects,
    priced generically; otherwise a clean part references both clean
    children and a dirty one a clean child unless both are dirty.
    """
    caps = [min(2**k, 2 + d) for k in range(n)]
    caps[-1] = min(caps[-1], 4)
    if n > 1:
        caps[-2] = min(caps[-2], 2 + min(d, 8))

    def refined(k: int, w: int, x: int) -> int:
        if k < n - 2:
            return _split_level(w, x)
        return _quad_level(w, x) if k == n - 2 else _generic_level(w, x)

    low = [min(c, 6) for c in caps]
    return max(
        _ceiling(n, caps, refined),
        _ceiling(n, low, lambda _k, w, x: _generic_level(w, x)),
    )


@cache
def _price(width: int, j: int) -> int:
    return len(_group(_select(width, j)))


def _generic_level(w: int, below: int) -> int:
    """Every child index once, the other slots at the longest selector."""
    prices = sorted(_price(below, j) for j in range(below))
    return 5 * w + sum(prices) + (2 * w - below) * prices[-1]


@cache
def _quad_level(w: int, below: int) -> int:
    """The w dearest distinct quads over ``below`` pair values, all used."""
    costs = sorted(
        6 + _price(below, a)
        if a == b and _price(below, a) > 1
        else 5 + _price(below, a) + _price(below, b)
        for a in range(below)
        for b in range(below)
    )
    pairs = [(a, b) for a in range(below) for b in range(below)]
    best = 0
    for chosen in combinations(range(len(pairs)), w):
        if len({x for k in chosen for x in pairs[k]}) == below:
            best = max(best, sum(_quad_cost(below, *pairs[k]) for k in chosen))
    assert best <= sum(costs[-w:])
    return best


def _quad_cost(below: int, a: int, b: int) -> int:
    if a == b and _price(below, a) > 1:
        return 6 + _price(below, a)
    return 5 + _price(below, a) + _price(below, b)


@cache
def _split_level(w: int, below: int) -> int:
    """Clean parts, single-dirty parts and doubles, every index referenced."""
    best = -1
    for clean in range(min(2, w) + 1):
        for kept in range(min(2, below) + 1):
            if clean and kept != 2:
                continue
            for doubles in range(w - clean + 1):
                for slots in combinations(range(below), kept):
                    best = max(best, _split_cost(w, below, clean, doubles, slots))
    return best


def _split_cost(
    w: int, below: int, clean: int, doubles: int, slots: tuple[int, ...]
) -> int:
    dirty, kept = w - clean, len(slots)
    singles, fresh = dirty - doubles, below - kept
    if (singles and not kept) or dirty + doubles < fresh:
        return -1
    if (not fresh and dirty + doubles) or (not clean and singles < kept):
        return -1
    lc = [_price(below, j) for j in slots]
    ld = [_price(below, j) for j in range(below) if j not in slots]
    top = max(lc, default=0)
    refs = (
        clean * sum(lc) + singles * top if clean else sum(lc) + (singles - kept) * top
    )
    refs += sum(ld) + (dirty + doubles - fresh) * max(ld, default=0)
    return 5 * w + refs


def _ceiling(n: int, caps: list[int], level: Callable[[int, int, int], int]) -> int:
    """Max over width profiles (m_0 = 1, at most two leaves) by DP.

    A level of w subtables over x children pays 5 a subtable plus its
    selectors; x <= 2w and w <= x^2.  The leaves add 5 each, less 2.
    """
    reach = {1: -2}
    for k in range(n):
        nxt: dict[int, int] = {}
        for w, v in reach.items():
            for x in range(1, (caps[k + 1] if k + 1 < n else 2) + 1):
                if 2 * w < x or w > x * x:
                    continue
                c = level(k, w, x)
                if c >= 0 and v + c > nxt.get(x, -(1 << 60)):
                    nxt[x] = v + c
        reach = nxt
    return max(v + 5 * leaves for leaves, v in reach.items())
