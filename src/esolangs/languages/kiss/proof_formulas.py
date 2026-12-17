"""Kiss workspace and rewrite terms: finite maxima and the shared levels.

Sizes count atoms (``S``/``K`` leaves); ``kiss-v1`` prices an atom at 8
bits and the input counters at 1 + 2bl(n).  For the shared levels of
:func:`~esolangs.languages.kiss.generator._shared`, write ``C_d`` for
``R_d (R_{d+1} (.. R_n))``, ``V_d`` for the vector a row's bit takes at
level d (``A`` or ``C``), ``w_d`` for the level's width and ``X_0 = I``.

Each level runs one fixed script from ``R_d C_{d+1} X_d``: S copies r, S
copies r, K drops r, S copies s, S copies r, K drops r, S copies s, K drops
s, the read, then five rewrites to ``C_{d+1} X_{d+1}`` with
``X_{d+1} = K V_d C_{d+1} X_d``.  With c = |C_{d+1}| and x = |X_d| the
level peaks at ``|C_d| + x + max(2c + x - 5, c + 2x - 7)``.  Nothing forces
the state until ``R_n X_n``: forcing ``V X`` makes w S-copies of X and one
for ``I = SKK``, leaving ``X (K N_1 X) .. (K N_w X)``; X's head then drops
its C.  So at level k's ``SKK`` the size is ``2 + 2|X_k| + Θ_k`` with
``Θ_k = Σ_{m≥k} (w_m (1 + |X_m|) + |N_m|)``, ``|N_m|`` the vector's
selector atoms.  Picking a selector copies only its chosen thunk
``K N X_m``; that selector and N lie inside ``X_m``, so picking never
exceeds the forcing peak.  Every size grows with each level's ``|V_d|`` and
any bit string is a row, so the larger vector at every level is the exact
worst row.  Rewrites are path-dependent only through the selectors picked,
so the worst is the longest path through the levels' subtables.
"""

from collections.abc import Sequence

from esolangs.generation.reachable import worst_run
from esolangs.languages.kiss.generator import _I, _KS, _LEAF_TERM, _STEP, _THEN, _select
from esolangs.languages.kiss.interpreter import _Machine
from esolangs.runtime.combinators import Term, parse
from esolangs.runtime.io import ScriptedIO


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """P: finite peaks for arities four through ten; W: shared levels or a lookup."""
    peaks = (607, 1247, 7231, 29167, 30345, 37825, 46377)
    plan = _plan(program)
    atoms = _peak(*plan) if plan else _lookup_walk(n, program)[1]
    return {
        "P": peaks[n - 4] if 4 <= n <= 10 else 0,
        "W": 8 * atoms + 1 + 2 * n.bit_length() if atoms else 0,
    }


def execution_terms(n: int, program: str) -> dict[str, int]:
    """K: the shared levels' or a lookup's worst rewrites, zero for the rest."""
    plan = _plan(program)
    return {"K": _rewrites(*plan) if plan else _lookup_walk(n, program)[0]}


def _lookup_walk(n: int, program: str) -> tuple[int, int]:
    """Return a lookup program's most rewrites and atoms, else zeros.

    Walked between reads over every row; its unread closures copy by S and
    count unfolded, as ``kiss-v1`` does.
    """
    if _STEP not in program:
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
        lambda machine: machine.bits,
        expression,
        n,
    )


type _Plan = tuple[list[int], list[int], list[tuple[list[int], list[int]]]]


def _atoms(term: Term) -> int:
    stack, count = [term], 0
    while stack:
        current = stack.pop()
        if isinstance(current, str):
            count += 1
        else:
            stack.extend(current)
    return count


def _items(term: Term) -> list[Term] | None:
    """Return x_1 .. x_k of ``λs. s x_1 .. x_k``, else None."""
    items = []
    while (
        isinstance(term, tuple)
        and isinstance(term[0], tuple)
        and term[0][0] == "S"
        and isinstance(term[1], tuple)
        and term[1][0] == "K"
    ):
        items.append(term[1][1])
        term = term[0][1]
    return items[::-1] if items and term == _I else None


def _part(term: Term, path: str) -> Term | None:
    """Follow ``path`` (``f`` function, ``a`` argument) through applications."""
    for step in path:
        if not isinstance(term, tuple):
            return None
        term = term[step == "a"]
    return term


#: Fixed parts of ``R`` by path; the vectors sit inside ``(K A)`` at
#: ``faaaa`` and ``(K C)`` at ``aa``.
_FRAME = (
    ("ff", "S"),
    ("faf", ("S", _KS)),
    ("faaf", ("S", ("K", ("S", _KS)))),
    ("faaaf", _THEN),
    ("faaaaf", "K"),
    ("af", _THEN),
    ("aaf", "K"),
)


def _vectors(term: Term) -> tuple[list[Term], list[Term]] | None:
    """Split ``R = λr s. S (r (A s)) (r (C s))`` into A's and C's items."""
    if any(_part(term, path) != part for path, part in _FRAME):
        return None
    zero, one = _part(term, "faaaaa"), _part(term, "aaa")
    items = _items(zero) if zero else None, _items(one) if one else None
    if items[0] is None or items[1] is None or len(items[0]) != len(items[1]):
        return None
    return items[0], items[1]


def _plan(program: str) -> tuple[_Plan, list[Sequence[int]]] | None:
    """Return the shared levels' sizes and selected indices, else None.

    The plan is ([|C_0|, .., |C_n|], [w_0, .., w_n], per level the
    A and C items' atoms) and per level the A and C selector indices.
    """
    try:
        term = parse(program, "KS", "Kiss", "")
    except ValueError:
        return None
    if not isinstance(term, tuple) or term[1] != _I:
        return None
    rest, levels, sizes = term[0], [], []
    while isinstance(rest, tuple) and (split := _vectors(rest[0])) is not None:
        levels.append(split)
        sizes.append(_atoms(rest))
        rest = rest[1]
    leaves = _items(rest)
    if (
        not levels
        or leaves is None
        or any(x not in _LEAF_TERM.values() for x in leaves)
    ):
        return None
    widths = [len(zero) for zero, _ in levels] + [len(leaves)]
    if widths[0] != 1:
        return None
    picks: list[Sequence[int]] = []
    for depth, halves in enumerate(levels):
        width = widths[depth + 1]
        found = [[_index(item, width) for item in half] for half in halves]
        if any(j is None for half in found for j in half):
            return None
        picks.append([j for half in found for j in half if j is not None])
    atoms = [([*map(_atoms, zero)], [*map(_atoms, one)]) for zero, one in levels]
    return ([*sizes, _atoms(rest)], widths, atoms), picks


def _index(term: Term, width: int) -> int | None:
    """Return j when ``term`` is the generator's ``λa_0 .. a_{width-1}. a_j``."""
    j, core = 0, term
    while isinstance(core, tuple) and core[0] == "K":
        j, core = j + 1, core[1]
    return j if j < width and _select(width, j) == term else None


def _peak(plan: _Plan, _: list[Sequence[int]]) -> int:
    """Return the most atoms any row's expression holds."""
    sizes, widths, atoms = plan
    n = len(atoms)
    state, peak, states, thetas = 3, 0, [3], []
    for depth, (zero, one) in enumerate(atoms):
        below = sizes[depth + 1]
        peak = max(
            peak,
            sizes[depth] + state + max(2 * below + state - 5, below + 2 * state - 7),
        )
        items = max(sum(zero), sum(one))
        thetas.append(widths[depth] * (1 + state) + items)
        state += 1 + (3 + 2 * widths[depth] + items) + below
        states.append(state)
    thetas.append(widths[n] * (1 + state) + 2 * widths[n])
    tail = 0
    for depth in range(n, -1, -1):
        tail += thetas[depth]
        peak = max(peak, 2 + 2 * states[depth] + tail)
    return peak


def _rewrites(plan: _Plan, picks: list[Sequence[int]]) -> int:
    """Return the most rewrites, longest over the levels' subtables."""
    _, widths, _ = plan
    n = len(picks)
    longest = [0] * widths[n]
    for depth in range(n - 1, -1, -1):
        width, chosen = widths[depth], picks[depth]
        longest = [
            max(
                _pick(widths[depth + 1], j) + 1 + longest[j]
                for j in (chosen[node], chosen[width + node])
            )
            for node in range(width)
        ]
    # 14 a level, forcing w + 2 a level, n heads dropping their C, the
    # root's I (two) and its thunk (one), and the leaf's two outputs.
    return 14 * n + sum(widths) + 2 * (n + 1) + n + 3 + longest[0] + 2


def _pick(width: int, j: int) -> int:
    """Rewrites for ``λa_0 .. a_{width-1}. a_j`` to reach a_j."""
    rest = width - 1 - j
    return j + (2 if rest == 0 else 3 * rest - 2)
