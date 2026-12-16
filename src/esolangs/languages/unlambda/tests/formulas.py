"""Unlambda's logical workspace: weighted terms and bound-share copies."""

from esolangs.languages.unlambda.generator import _PAIR_SELECT, _READ_SEL
from esolangs.languages.unlambda.interpreter import _App, _Cmd, _parse, _Term

_ARITIES = (2, 3, 4)


def _weight(term: _Term) -> int:
    """Leaves of ``term``, each ``k`` and ``s`` counted twice."""
    total, todo = 0, [term]
    while todo:
        node = todo.pop()
        if isinstance(node, _App):
            todo += (node.f, node.a)
        else:
            total += 2 if isinstance(node, _Cmd) and node.name in "ks" else 1
    return total


def _bound_weight(term: _Term) -> int:
    """Weight of the largest ``X`` in an ``@`-node applied to ``dX``, else 0."""
    best, todo = 0, [term]
    while todo:
        node = todo.pop()
        if not isinstance(node, _App):
            continue
        todo += (node.f, node.a)
        if (
            isinstance(node.f, _App)
            and node.f.f == _Cmd("@")
            and isinstance(node.a, _App)
            and node.a.f == _Cmd("d")
        ):
            best = max(best, _weight(node.a.a))
    return best


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Distinguish the constant chain, pair tree and pair list; measure terms.

    R marks the pair tree (n>=6), whose n selectors end the program, and
    H counts its last-input echo nodes.  Its peak is the task plus two
    continuation copies of the weighted term, less 480 bits per selector
    and 48 per echo: exact on all 19 pair-tree corpus and random programs
    at n=6..8 (2026-12-15).
    """
    flat = program.replace("\n", "")
    if flat in ("`@`d" * n + ".0", "`@`d" * n + ".1"):
        return {"C": 1, "R": 0, "H": 0, "P": 0, "S": 0, "F": 0}
    if _PAIR_SELECT in flat:
        return {"C": 0, "R": 0, "H": 0, "P": 0, "S": 0, "F": 1}
    term = _parse(program)
    pair = int(flat.endswith(_READ_SEL * n + "v"))
    return {
        "C": 0,
        "R": pair,
        "H": pair * flat.count("`|"),
        "P": _weight(term),
        "S": _bound_weight(term),
        "F": 0,
    }
