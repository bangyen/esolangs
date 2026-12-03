"""Written-workspace bounds, including post-halt finalization."""

from decimal import Decimal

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
    units = _tree_units(n)
    digits = Decimal(4 * n + 20 + 2 * units).adjusted() + 1
    # Both bottom masks mention each literal. Every complete parent layer
    # adds all ordered pairs with that literal on exactly one side.
    references = 2 + sum(
        2 * ((1 << (1 << h)) - 1) for h in range(1, saturated_residual_levels(n))
    )
    first = max(0, digits - 1 - Decimal(4 * n + 6).adjusted())
    second = max(0, digits - 1 - Decimal(7 * n + 10).adjusted())
    # One missing body can remove a mention of both literals. Its saved
    # body charge must cover the two discounts even at very wide addresses.
    second = min(second, 12 + digits - first)
    discount = (references - 1) * first + references * second
    return {"S": units, "N": nodes, "D": discount}


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Price the largest attainable command cursor at this arity."""
    return {"S": _tree_units(n)}
