"""Bounds for written state and emitted label chains."""

import re
from decimal import Decimal

from esolangs.generation.decision import saturated_residual_levels

_TOKEN = re.compile(r"\d+|[{}<>^v\\/]")


def workspace_terms(n: int, program: str) -> dict[str, int]:
    """Count tokens and identify the constant-prefix workspace."""
    source = "".join(program.split())
    return {
        "R": len(_TOKEN.findall(program)),
        "C": int(source.startswith("/" * (8 * n))),
    }


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the leads, fall-throughs and odd labels in the default chain layout."""
    height = saturated_residual_levels(n)
    parents = 1 << (n - height - 1)
    # Above these parents every population cap doubles. Summing G(x,2x)
    # gives twice the parent count; at most 4x/3 heads per layer need names.
    blocks = parents - 1
    moves = 0
    occurrences = 2 * blocks + 2 * n
    labels = 4 * blocks // 3 + 2 * n
    for remaining in range(height, -1, -1):
        children = (1 << (1 << remaining)) - 2
        blocks += parents
        moves += min(parents, 4 * parents - 2 * children)
        occurrences += min(2 * parents + children // 2, 4 * parents - children)
        labels += min(children, 4 * parents // 3)
        parents = children
    labels = min(labels, occurrences // 2)
    digits = Decimal(2 * labels + 1).adjusted() + 1
    # Every name is defined and referenced. Deduct both short spellings.
    short = (10**digits - 10) // 18 - (digits - 1)
    size = 8 * blocks + moves + 16 * n + 22 + labels + occurrences * digits - 2 * short
    return {"S": size}
