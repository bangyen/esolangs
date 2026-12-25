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

A table few states answer declares each state once instead (:func:`_walk`):
two adjacent ones at n=12 239 -> 110 chars.

Size:
    O(T): the diagram has O(T/n) nodes and a name O(n) chars.
    n=4 parity: 68 chars, n=10 random 1847: 1,218 chars.
"""

from collections import Counter

from esolangs.generation.helpers import _validate_truth_table
from esolangs.generation.machine import Machine, machine
from esolangs.generation.projection import _residual_ids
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


def _read(zero: str, one: str) -> str:
    """Return the node that reads an input, or reads past it to equal halves."""
    return zero + "I." if zero == one else one + zero + "Q:"


def _repeated(parents: Counter[int]) -> list[int]:
    """Return the residuals to name, those with two parents or more."""
    return [node for node, count in parents.items() if node >= 2 and count >= 2]


def _tree(table: str, n: int) -> str:
    """Return the decision tree, a residual with several parents declared once."""
    diagram = _residual_ids(table, n)
    children = diagram.children
    nodes = [node for level in reversed(diagram.levels[:n]) for node in level]
    named = _repeated(Counter(c for node in nodes for c in set(children[node])))
    names = {node: _name(k) for k, node in enumerate(named)}
    texts = dict(enumerate(_LEAF))
    declared = ""
    for node in nodes:
        zero, one = children[node]
        text = _read(texts[zero], texts[one])
        if node in names:
            declared += f"{names[node]}={text};"
            text = names[node] + " "
        texts[node] = text
    body = declared + texts[diagram.levels[0][0]]
    return _BRANCH * ("Q:" in body) + _IGNORE * ("I." in body) + body


def _walk(found: Machine, n: int) -> str:
    """Declare each state once and apply the start to one token an input.

    ``A = [zero one zero ?:. leaf 0:]`` takes a token: ``d`` picks the read, with
    ``zero`` again at EOF, and the last token, ``e``, the state's leaf.  The
    declarations recur, and each read passes the tokens left to the next state.
    """
    # The two names past the states' are the tokens.
    *names, go, stop = map(_name, range(len(found.answers) + 2))
    declared = f"{go}=[[0]];{stop}=[[1]];"
    for state, answer in enumerate(found.answers):
        # An unreachable move stays.
        zero, one = (
            names[state if (to := half[state]) is None else to] for half in found.moves
        )
        declared += f"{names[state]}=[{zero} {one} {zero}?:.{_LEAF[bool(answer)]}0:];"
    tokens = " ".join([stop, *[go] * n, names[found.start]])
    return declared + tokens + "." * (n + 1)


def bruijndejx(truth_table: str) -> str:
    """Build a program printing ``truth_table[row]`` after reading every input."""
    n = _validate_truth_table(truth_table)
    programs = [_tree(truth_table, n)]
    if (found := machine(truth_table)) is not None:
        programs.append(_walk(found, n))
    return min(programs, key=len)


def bruijndejx_request(request: GenerationRequest) -> Program:
    """Emit source through a typed backend request."""
    return bruijndejx(request.table)
