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
Interchangeable inputs drop answers from a list of leaves instead
(:func:`_counted`): majority at n=12 375 -> 84 chars.  A state machine
declares each state once instead (:func:`_walk`): longest-run parity at
n=12 646 -> 383 chars.  Two numbers' bits go in step, the first one's held as
the tokens (:func:`_walk_halves`): a < b on six bits each, 792 -> 144 chars.

Size:
    O(T): at most T + 2n + 106 chars at n=6..8, T/2 + 2n + 240 at n=9..14 and
    359T/1024 + 2n + 3260 beyond, from the list (docs/proofs/bruijndejx-size.md).
    A fold saves at least a 3-char leaf and the ``I`` header costs 13.
    n=4 parity: 44 chars, n=10 random 1847: 744 chars.  Constant
    tables: 2n + 16.

Decisions:
    Names alone are O(T log T) at worst, as identifiers lengthen with their
    count; the race keeps the inline bound.  At n=10 random 1847 the inline
    tree is 3,875 chars, every residual named 2,594, multi-parent residuals
    named 1,218 ([ablations.named_sharing_20261117]).
"""

import re
from collections import Counter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import halves_machine, machine, pairs
from esolangs.generation.projection import (
    ResidualDiagram,
    SignedSum,
    _residual_ids,
    input_weights,
    signed_sums,
)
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


def _counted(counted: SignedSum) -> str:
    """Drop its weight in answers from a list for each set input.

    The entries are :func:`signed_sums`' answers as leaves, sum 0
    nearest the selector.  ``STEP k s = k (? s (D s) s)`` reads a bit and on
    1 drops its input's weight in entries (``D s`` is ``s`` under that many
    lambdas), on 0 if it is negative; an ignored input's step is
    ``k (? s s s)``.  The steps are applied inside out to the identity, first
    input innermost, so its read is the head.  A step used once stands inline.
    """
    uses = Counter(counted.weights)
    head, steps = "", {}
    for weight in sorted(uses):
        size = abs(weight)
        drop = f"{'[' * size}{size}{']' * size}" if weight else " 0 "
        text = f"[[0{drop}0?:.1.]]" if weight >= 0 else f"[[0 0{drop}?:.1.]]"
        if uses[weight] > 1:
            steps[weight] = _name(head.count(";"))
            head += f"{steps[weight]}={text};"
        else:
            steps[weight] = text
    entries = "".join(_LEAF[int(bit)] for bit in reversed(counted.outputs))
    levels = "".join(steps[weight] + "." for weight in counted.weights)
    return f"{head}{entries}[0][0]{levels}."


def _walk(table: str) -> str | None:
    """Declare each state once and apply the start to one token an input.

    ``A = [zero one zero ? leaf 0]`` takes a token: ``d`` picks the read, with
    ``zero`` again at EOF, and the last token, ``e``, the state's leaf.  The
    declarations recur, and each read passes the tokens left to the next
    state.  Contains 01011 at n=12: 323 -> 145 chars.
    """
    if (found := machine(table)) is None:
        return None
    states = range(len(found.answers))
    # The two names past the states' are the tokens.
    names = [_name(k) for k in range(len(states) + 2)]
    go, stop = names[-2:]
    declared = ""
    for state in states:
        zero, one = (
            names[state if (to := half[state]) is None else to] for half in found.moves
        )
        leaf = _LEAF[bool(found.answers[state])]
        declared += f"{names[state]}=[{zero} {one} {zero}?:.{leaf}0];"
    arity = len(table).bit_length() - 1
    tokens = " ".join([stop, *[go] * arity, names[found.start]])
    return f"{go}=[[0]];{stop}=[[1]];{declared}{tokens}"


def _walk_halves(table: str, n: int) -> str | None:
    """Walk two halves in step: the first one's inputs become the tokens.

    ``STEP next k = ? (next (k 0)) (next (k 1)) (next (k 0))`` reads an input and
    hands ``k``, at first the start state, its token, which picks one of the
    next state's two reads.  ``_walk``'s last token picks its leaf.
    """
    if (found := halves_machine(table, n)) is None:
        return None
    paired = pairs(found)
    k = len(paired.answers)
    names = [_name(at) for at in range(k + 3)]
    zero, one, step = names[k:]
    declared = ""
    for state, answer in enumerate(paired.answers):
        reads = ""
        for zeros, ones in paired.moves:
            low, high = zeros[state], ones[state]
            reads += f"{names[low]} {names[high]} {names[low]}?:."
        declared += f"{names[state]}=[{reads}{_LEAF[bool(answer)]}0];"
    declared += f"{zero}=[[[0]]];{one}=[[[1]]];"
    declared += f"{step}=[[{zero} 0.1.{one} 0.1.{zero} 0.1.?:]];"
    levels = ".".join([step] * (n // 2))
    return f"{declared}{names[0]}[[[[2]]]0]{levels}"


def bruijndejx(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after reading every input."""
    n = _validate_truth_table(truth_table)
    diagram = _residual_ids(truth_table, n)
    root = diagram.levels[0][0]
    shared = min(
        (_implicit_dots(_shared(diagram, n, echo=echo)) for echo in (False, True)),
        key=len,
    )
    if root >= 2:
        for counted in signed_sums(input_weights(truth_table, n)):
            shared = min(shared, _implicit_dots(_counted(counted)), key=len)
        if (walked := _walk(truth_table)) is not None:
            shared = min(shared, walked, key=len)
        if (walked := _walk_halves(truth_table, n)) is not None:
            shared = min(shared, walked, key=len)
    if root >= 2 and diagram.constants[root] is None:
        listed = min(map(_implicit_dots, _lists(diagram, n)), key=len, default="")
        if listed and len(listed) < len(shared):
            return listed
    return shared


#: The page adds "sufficient trailing ``.``" to an expression short of them,
#: so the applications closing a body, a declaration or the root are implicit.
_TRAILING_DOTS = re.compile(r"[.:]+(?=[\];]|$)")


def _implicit_dots(program: str) -> str:
    """Drop the applications that end an expression."""
    return _TRAILING_DOTS.sub("", program)


def _echoes(diagram: ResidualDiagram, n: int) -> dict[int, tuple[int, int]]:
    """Map each node over two constants of height h >= 1 to (one's bit, h)."""
    constants = diagram.constants
    found = {}
    for level, nodes in enumerate(diagram.levels[: n - 1]):
        for node in nodes:
            zero, one = diagram.children[node]
            low, high = constants.get(zero), constants.get(one)
            if low is not None and high is not None and low != high:
                found[node] = (high, n - 1 - level)
    return found


def _shared(diagram: ResidualDiagram, n: int, *, echo: bool) -> str:
    """Return the tree, multi-parent residuals named where that is shorter.

    With ``echo`` a node over two constants of height h prints whichever
    leaf its read picks after a named drain of h ``I`` reads, so both
    constants' reads stand once (x1 at n=12: 80 -> 69 chars).
    """
    children = diagram.children
    root = diagram.levels[0][0]
    echoes = _echoes(diagram, n) if echo else {}
    order = [node for level in reversed(diagram.levels[:n]) for node in level]
    parents = dict.fromkeys(order, 0)
    for node in order:
        if node not in echoes:
            for child in set(children[node]):
                if child >= 2:
                    parents[child] += 1
    reached = {root}
    for node in reversed(order):
        if node in reached and node not in echoes:
            reached.update(children[node])
    order = [node for node in order if node in reached]
    # Names in node order: ranking by parent count saved 0% at n = 7, 8 and
    # 0.46% at n = 11 (retired 2026-11-27); names stay one letter to n = 10.
    rank = {node: k for k, node in enumerate(n for n in order if parents[n] >= 2)}
    heights = sorted({h for node, (_, h) in echoes.items() if node in reached})
    drains = {h: _name(len(rank) + k) for k, h in enumerate(heights)}
    return min(
        (_emit(diagram, order, named, echoes, drains) for named in ({}, rank)), key=len
    )


def _emit(
    diagram: ResidualDiagram,
    order: list[int],
    named: dict[int, int],
    echoes: dict[int, tuple[int, int]],
    drains: dict[int, str],
) -> str:
    """Spell the residuals in ``order``, declaring the ``named`` ones."""
    children = diagram.children
    texts = {0: _LEAF[0], 1: _LEAF[1]}
    branch = bool(echoes) or any(
        children[node][0] != children[node][1] for node in order if node >= 2
    )
    ignore = bool(drains) or any(
        children[node][0] == children[node][1] for node in order if node >= 2
    )
    declarations = [_BRANCH * branch, _IGNORE * ignore]
    declarations += [f"{name}=[0 {'I.' * h}];" for h, name in drains.items()]

    def ref(child: int) -> str:
        return _name(named[child]) + " " if child in named else texts[child]

    for node in order:
        if node < 2:
            continue
        zero, one = children[node]
        if node in echoes:
            bit, height = echoes[node]
            drain = drains[height]
            text = f"{_LEAF[bit]}{drain}.{_LEAF[1 - bit]}{drain}.Q:"
        elif zero == one:
            text = ref(zero) + "I."
        else:
            text = ref(one) + ref(zero) + "Q:"
        if node in named:
            declarations.append(f"{_name(named[node])}={text};")
        else:
            texts[node] = text
    return "".join(declarations) + texts[diagram.levels[0][0]]


def bruijndejx_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return bruijndejx(request.table)
