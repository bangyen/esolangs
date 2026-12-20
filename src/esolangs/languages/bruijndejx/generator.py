r"""Bruijndejx Boolean program generator: a shared decision tree of ``?`` reads.

``Q = [[1 0 1?:.]]`` is the two-way read: ``one zero Q:`` reads a bit and
continues with ``zero`` or ``one``, and with ``zero`` at EOF, so a missing
input reads as 0.  ``I = [0 0 0?:.]`` reads a bit (or EOF) and continues
with its one argument, so an input a residual ignores costs ``I.``.  Leaves
``*/.`` and ``*\.`` write their bit and halt.  A residual with two or more
parent edges is declared once under a short name and referenced; the rest
are inline, so each residual's text appears once.  The root is the last
item, a bare expression; inputs are read first to last, the answer after
the last read.

Both that shared form and the all-inline tree are priced arithmetically and
only the shorter is built.  Dense tables instead ship a flat list of residual
names indexed by the inputs above them (:func:`_list`); generation stays O(T).

Size:
    O(T): at most T + 2n + 106 chars at n=6..8, T/2 + 2n + 240 at n=9..14 and
    359T/1024 + 2n + 3260 beyond, from the list (docs/proofs/bruijndejx-size.md).
    A fold saves at least a 3-char leaf and the ``I`` header costs 13.
    n=4 parity: 69 chars, n=10 random 1847: 772 chars.  Constant
    tables: 2n + 16.

Decisions:
    Names alone are O(T log T) at worst, as identifiers lengthen with their
    count; the race keeps the inline bound.  At n=10 random 1847 the inline
    tree is 3,875 chars, every residual named 2,594, multi-parent residuals
    named 1,218 ([ablations.named_sharing_20261117]).
"""

from collections import Counter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.projection import ResidualDiagram, _residual_ids
from esolangs.generation.requests import GenerationRequest
from esolangs.runtime._program import Program

__all__ = ["bruijndejx"]

_LEAF = ("*/.", "*\\.")
_BRANCH = "Q=[[1 0 1?:.]];"
_IGNORE = "I=[0 0 0?:.];"
_FIRST = "abcdefghijklmnopqrstuvwxyzABCDEFGHJKLMNOPRSTUVWXYZ_"
_REST = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_'"


def _name(k: int) -> str:
    """Return the ``k``-th identifier, shortest first, never ``Q`` or ``I``."""
    text = _FIRST[k % len(_FIRST)]
    k //= len(_FIRST)
    while k:
        k -= 1
        text += _REST[k % len(_REST)]
        k //= len(_REST)
    return text


def _name_length(k: int) -> int:
    length, block = 1, len(_FIRST)
    while k >= block:
        k -= block
        block *= len(_REST)
        length += 1
    return length


#: ``STEP k d s = k (W d) (? s (d s) s)`` with ``W d f = d (d f)``: reads a bit
#: and on 1 drops as many entries as ``d`` does; ``IGNORED k d s = k d (I s)``.
_STEP = "[[[0 0 1.0?:.[0 2.2.]2:]]]"
_IGNORED = "[[[0I.1 2:]]]"


def _list(diagram: ResidualDiagram, rows: list[int], cut: int) -> str:
    """Index the residuals at level ``cut`` from a flat list of their names.

    Missing dots are added at the end, so ``e_m .. e_0 S`` applies the
    selector S to every entry, row 0 first.  S is STEP once a level above the
    cut, applied inside out to ``K``, which drops one entry, and the
    identity; the entry it picks reads the remaining inputs and halts, so
    the entries after it never run.  ``rows`` are the level's residuals in
    row order.  An ignored level above the cut stores nothing.
    """
    children = diagram.children
    upper = [
        any(children[node][0] != children[node][1] for node in level)
        for level in diagram.levels[:cut]
    ]
    used = Counter(rows)
    lower = [node for level in reversed(diagram.levels[cut:-1]) for node in level]
    parents = Counter(
        child for node in lower for child in set(children[node]) if child >= 2
    )
    step, ignored = _name(0), _name(1)
    names: dict[int, str] = {}
    issued = 1 + (not all(upper))
    for node, _ in used.most_common():
        names[node] = _name(issued)
        issued += 1
    texts = {0: _LEAF[0], 1: _LEAF[1]}
    declared = []
    branch = fold = False
    for node in lower:
        zero, one = children[node]
        left, right = (names[c] + " " if c in names else texts[c] for c in (zero, one))
        branch, fold = branch or zero != one, fold or zero == one
        text = left + "I." if zero == one else right + left + "Q:"
        if node not in names and parents[node] >= 2:
            names[node] = _name(issued)
            issued += 1
        if node in names:
            declared.append(f"{names[node]}={text};")
        else:
            texts[node] = text
    fold = fold or not all(upper)
    head = _BRANCH * branch + _IGNORE * fold + f"{step}={_STEP};"
    if not all(upper):
        head += f"{ignored}={_IGNORED};"
    levels = "".join((step if reads else ignored) + "." for reads in upper)
    entries = " ".join(names[node] for node in reversed(rows))
    return f"{head}{''.join(declared)}{entries}[0][[1]][[0]]{levels}:"


#: Inputs a listed residual may leave: names of four-input residuals cost
#: more than their shorter list saves at every table size in reach.
_SUFFIXES = (1, 2, 3)


def _lists(diagram: ResidualDiagram, n: int) -> list[str]:
    """Return the flat list at each cut that leaves :data:`_SUFFIXES` inputs."""
    children = diagram.children
    rows = [diagram.levels[0][0]]
    made = []
    for cut in range(1, n):
        reads = any(children[x][0] != children[x][1] for x in diagram.levels[cut - 1])
        width = 2 if reads else 1
        rows = [child for node in rows for child in children[node][:width]]
        if n - cut in _SUFFIXES:
            made.append(_list(diagram, rows, cut))
    return made


def bruijndejx(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after reading every input."""
    n = _validate_truth_table(truth_table)
    diagram = _residual_ids(truth_table, n)
    children = diagram.children
    root = diagram.levels[0][0]
    order = [node for level in reversed(diagram.levels[:n]) for node in level]
    parents = dict.fromkeys(order, 0)
    for node in order:
        for child in set(children[node]):
            if child >= 2:
                parents[child] += 1
    # Names in node order: ranking by parent count saved 0% at n = 7, 8 and
    # 0.46% at n = 11 (retired 2026-11-27); names stay one letter to n = 10.
    rank = {node: k for k, node in enumerate(n for n in order if parents[n] >= 2)}

    def price(named: dict[int, int]) -> tuple[int, bool, bool]:
        """Return total chars and whether ``Q`` and ``I`` are used."""
        size = {0: 3, 1: 3}
        branch = ignore = False
        total = 0
        for node in order:
            zero, one = children[node]
            cost = [
                _name_length(named[c]) + 1 if c in named else size[c]
                for c in (zero, one)
            ]
            if zero == one:
                size[node] = cost[0] + 2
                ignore = True
            else:
                size[node] = cost[0] + cost[1] + 2
                branch = True
            if node in named:
                total += _name_length(named[node]) + 2 + size[node]
        total += size[root] + len(_BRANCH) * branch + len(_IGNORE) * ignore
        return total, branch, ignore

    named = min(({}, rank), key=lambda names: price(names)[0])
    shared, branch, ignore = price(named)
    if root >= 2 and diagram.constants[root] is None:
        listed = min(_lists(diagram, n), key=len, default="")
        if listed and len(listed) < shared:
            return listed
    texts = {0: _LEAF[0], 1: _LEAF[1]}
    declarations = [_BRANCH * branch, _IGNORE * ignore]

    def ref(child: int) -> str:
        return _name(named[child]) + " " if child in named else texts[child]

    for node in order:
        zero, one = children[node]
        text = ref(zero) + "I." if zero == one else ref(one) + ref(zero) + "Q:"
        if node in named:
            declarations.append(f"{_name(named[node])}={text};")
        else:
            texts[node] = text
    return "".join(declarations) + texts[root]


def bruijndejx_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return bruijndejx(request.table)
