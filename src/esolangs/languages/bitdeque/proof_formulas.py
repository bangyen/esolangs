"""Written-workspace bounds, including post-halt finalization."""

from esolangs.generation.decision import residual_count_bound, saturated_residual_levels


def _tree_units(n: int) -> int:
    """Nodes plus repeated zero-edge pointers, excluding the final level."""
    if n <= 1:
        return 0
    saturated = saturated_residual_levels(n)
    depth = n - saturated - 1
    current = 1 << depth
    units = current - 1  # positional levels have two distinct children each
    for h in range(saturated, 0, -1):
        below = (1 << (1 << h)) - 2
        units += current + min(current, 2 * current - below)
        current = below
    return units


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Bound address spelling separately from the EJECT and INVERT tokens."""
    nodes = residual_count_bound(n, include_constants=False) - 2 if n >= 3 else 0
    return {"S": _tree_units(n), "N": nodes}


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Price the largest attainable command cursor at this arity."""
    return {"S": _tree_units(n)}
