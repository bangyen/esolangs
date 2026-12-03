"""Isolated canonical-rule mutants with semantic IDs independent of emission."""

from typing import Literal
from unittest.mock import patch

from esolangs.generation.decision import DecisionNode
from esolangs.languages.refractran import generator

Rule = Literal["constant_fold", "ignored_input", "subtree_sharing"]


def _diagram(table: str, n: int, rule: Rule) -> tuple[tuple[DecisionNode, ...], int]:
    nodes = [DecisionNode(n, 0, 0), DecisionNode(n, 1, 1)]
    seen: dict[DecisionNode, int] = {}
    semantics: dict[tuple[int, int, int], int] = {}

    def walk(depth: int, lo: int, hi: int) -> tuple[int, int]:
        if depth == n:
            return int(table[lo]), int(table[lo])
        mid = (lo + hi) // 2
        (zero, sz), (one, so) = walk(depth + 1, lo, mid), walk(depth + 1, mid, hi)
        if sz == so:
            semantic = sz
            if (sz <= 1 and rule != "constant_fold") or (
                sz > 1 and rule != "ignored_input"
            ):
                return zero, semantic
        else:
            semantic = semantics.setdefault((depth, sz, so), len(semantics) + 2)
        key = DecisionNode(depth, zero, one)
        if rule != "subtree_sharing" and key in seen:
            return seen[key], semantic
        index = len(nodes)
        nodes.append(key)
        seen[key] = index
        return index, semantic

    root, _ = walk(0, 0, len(table))
    return tuple(nodes), root


def ablate(table: str, rule: Rule) -> str:
    """Retain distinct inverse guards when a mutant emits two equal children."""
    branch = generator._branch

    def marked(
        counter: int, zero: int, one: int, selector: int, marker: int
    ) -> tuple[str, str, str]:
        return branch(
            counter, zero, one * marker if one == zero else one, selector, marker
        )

    with (
        patch.object(generator, "reduced_diagram", lambda t, n: _diagram(t, n, rule)),
        patch.object(generator, "_branch", marked),
    ):
        return generator.refractran(table)
