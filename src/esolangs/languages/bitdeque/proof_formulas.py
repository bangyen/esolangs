"""Written-workspace bounds, including post-halt finalization."""

from functools import partial

from esolangs.generation.decision import (
    ordered_address_digits,
    saturated_residual_levels,
)
from esolangs.languages.bitdeque._banks import Banks, bank_bits, entry_ops, selector_ops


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


def full_layout(n: int) -> Banks:
    """Count the four-command entries in the full decoder."""
    selector, suffix = bank_bits(n)
    blocks = sum(1 << (1 << j) for j in range(2, suffix + 1))
    return Banks(n, n, selector, suffix, blocks)


def _right(layout: Banks, depth: int, rank: int) -> int:
    return layout.prefix_address(depth + 1, 2 * rank + 1)


def _address(start: int, rank: int) -> int:
    return start + 4 * rank


def bank_price(n: int) -> int:
    """Count template characters for a full, uniformly used top alphabet."""
    layout = full_layout(n)
    total = sum(len(op) + 1 for op in entry_ops(layout) + selector_ops(layout))
    total += 7 + 12 * n + 23 - 1  # load reset, setter slots, tail, final separator
    start, child_digits = 11, 4
    for level in range(2, layout.suffix + 1):
        halves = 1 << (1 << (level - 1))
        words = halves**2
        total += 21 * halves + 25 * (words - halves) + (2 * halves - 1) * child_digits
        child_digits = ordered_address_digits(words, partial(_address, start))
        start += 4 * words
    for depth in range(layout.height):
        forks = 1 << depth
        total += 12 * forks + ordered_address_digits(
            forks, partial(_right, layout, depth)
        )
    entries = 1 << (n - layout.suffix)
    alphabet = 1 << (1 << layout.suffix)
    return total + 10 * entries + (entries // alphabet) * child_digits


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Price the source maximum from six inputs."""
    return {"F": bank_price(n) if n >= 6 else 0}


def execution_terms(n: int, _: str) -> dict[str, int]:
    """Race the tree's longest path with the bank's, at any kept inputs."""
    bank = 0
    for kept in range(6, n + 1):
        selector, suffix = bank_bits(kept)
        path = 4 * kept + 2 * suffix + 3 * (1 << selector) + 9
        bank = max(bank, path + 5 * (n - kept))
    return {"E": max(7 * n + 10, bank)}


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Price the terminal cursor and the longest selector flag stack."""
    if n < 6:
        return {"V": n + 2 + (4 * n + 21 + 2 * _tree_units(n)).bit_length()}
    layout = full_layout(n)
    return {"V": n - layout.selector + layout.choices + 2 + layout.end.bit_length()}
