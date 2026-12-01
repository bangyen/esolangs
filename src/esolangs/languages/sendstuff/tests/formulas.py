"""Exact size prices for the saturated SendStuff diagram."""

from checks.certification.resource_formula import _digits_sum
from esolangs.generation.decision import saturated_residual_levels


def _chars(n: int, _: str) -> int:
    """Price all saturated pairs, then the most expensive boundary pairs.

    Saturated layers contain every subtable. Replacing their children
    with a smaller set can only lower the cost over all ordered pairs.
    At the boundary each child is referenced once, and the remaining
    edges can take the widest names. Omitting a child saves at least
    nine base characters, more than its possible boundary saving in
    width (at most eight on a 64-bit truth table).

    Above the boundary, constants are no longer wider than numeric
    names. Actual names fit within the prefix of the full layer's
    name widths. A missing node saves its name twice (declaration and
    first incoming reference). The widest name at that layer is at
    most twice the narrowest: its number is at most start + start².
    One spare incoming reference therefore cannot recover the loss.
    """
    if n <= 5:
        return (38, 156, 210, 266, 390)[n - 1]
    if n <= 9:
        quarter = 1 << (n - 2)
        return 12 * quarter + 378 + 2 * (_digits_sum(quarter + 16) - _digits_sum(18))
    if n <= 11:
        return (4786, 9210)[n - 10]

    saturated = saturated_residual_levels(n)
    children = 2
    child_names = 2 * (1 + len(str(n)))
    chars = 110 + child_names  # macros and constant outputs
    serial = 2
    for arity in range(1, n + 1):
        full = arity <= saturated
        nodes = children**2 if full else 1 << (n - arity)
        branches = nodes - children if full else nodes
        numeric = nodes - 2 * full
        names = _digits_sum(serial + numeric) - _digits_sum(serial)
        if full:
            names += 2 * (1 + len(str(n - arity)))
        chars += 9 * nodes + branches
        if arity < n:
            chars += names  # the root is anonymous
        if full:
            chars += (2 * children - 1) * child_names
        elif arity == saturated + 1:
            widest = max(len(str(serial - 1)), 1 + len(str(n - saturated)))
            references = (2 * nodes - children) * widest + child_names
            if n == 19:
                # This is the sole boundary whose desired wide pairs do
                # not fit. The 174 wide names can appear together in
                # at most 174*173 distinct branches.
                references = min(references, 5 * nodes + 174 * 173)
            chars += references
        else:
            chars += child_names
        children, child_names = nodes, names
        serial += numeric
    return chars
