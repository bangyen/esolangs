"""Exact source and runtime prices for the selector banks."""

from collections.abc import Callable
from functools import partial

from esolangs.languages.iebel._banks import (
    Banks,
    bank_layout,
    selector_lines,
    suffix_bits,
)
from esolangs.runtime.memory import format_integer


def _width_sum(count: int, address: Callable[[int], int]) -> int:
    """Count address digits by locating each decimal cut in a sorted layer."""
    total = count
    cut = 10
    last = address(count - 1)
    while cut <= last:
        low, high = 0, count
        while low < high:
            mid = (low + high) // 2
            if address(mid) < cut:
                low = mid + 1
            else:
                high = mid
        total += count - low
        cut *= 10
    return total


def _right_child(layout: Banks, depth: int, rank: int) -> int:
    return layout.address(depth + 1, 2 * rank + 1, layout.full_decoder_lines)


def _word_address(start: int, children: int, rank: int) -> int:
    # Before rank, every diagonal multiple of children+1 saves a jump.
    return start + 3 * rank - (rank + children) // (children + 1)


def bank_price(layout: Banks) -> int:
    """Price a complete word alphabet, counting each physical line once."""
    total = sum(len(line) + 1 for line in selector_lines(layout.selectors))
    for depth in range(layout.height):
        nodes = 1 << depth
        total += 12 * nodes + _width_sum(nodes, partial(_right_child, layout, depth))

    tests = sum(len(str(4 + i)) for i in range(layout.selectors - 1)) + 1
    total += (tests + layout.selectors * (4 + layout.word_digits)) << layout.height
    total += 28  # two print/halt pairs
    start = layout.decoder_start + 4
    child_digits = sum(
        len(format_integer(layout.decoder_start + delta)) for delta in (0, 2)
    )
    for level in range(layout.suffix):
        children = 1 << (1 << level)
        words = children**2
        total += (
            7 * words + 5 * (2 * words - children) + (2 * children - 1) * child_digits
        )
        if level + 1 < layout.suffix:
            child_digits = _width_sum(words, partial(_word_address, start, children))
            start += 3 * words - children
    return total - 1


def size_terms(n: int, _: str) -> dict[str, int]:
    return {"F": bank_price(bank_layout(n, suffix_bits(n))) if n >= 7 else 0}


def execution_terms(n: int, _: str) -> dict[str, int]:
    if n < 7:
        return {"E": 0}
    layout = bank_layout(n, suffix_bits(n))
    return {"E": max(3 * n + 2, 2 * n + layout.suffix + layout.selectors + 5)}


def workspace_terms(n: int, _: str) -> dict[str, int]:
    if n < 7:
        return {"V": 0}
    layout = bank_layout(n, suffix_bits(n))
    registers = 270 + (layout.selectors + 3).bit_length()
    return {"V": registers + n.bit_length() + layout.full_lines.bit_length()}
