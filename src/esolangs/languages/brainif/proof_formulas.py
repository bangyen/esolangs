"""Arity-wide prices for the default BrainIf layouts."""

from dataclasses import dataclass
from decimal import Decimal
from functools import partial

from esolangs.generation.decision import bank_bits, ordered_address_digits
from esolangs.languages.brainif._banks import _output_lines, bank_widths


def _digits(value: int) -> int:
    return Decimal(value).adjusted() + 1


@dataclass(frozen=True)
class _Layout:
    selector: int
    suffix: int
    groups: int
    top: int
    select_start: int
    prefix_start: int
    end: int


def _layout(n: int, widths: tuple[int, int] | None = None) -> _Layout:
    selector, suffix = widths or bank_widths(n)
    choices = 1 << selector
    groups = 1 << (n - selector - suffix)
    top = 56 + 4 * sum(1 << (1 << j) for j in range(1, suffix))
    select = top + (choices + 2) * (1 << (1 << suffix))
    prefix = select + 3 * (choices - 1) - 1 + 3 * choices + choices * (choices - 1) // 2
    return _Layout(
        selector,
        suffix,
        groups,
        top,
        select,
        prefix,
        prefix + 3 * (groups - 1) + (choices + 1) * groups,
    )


def _right_target(layout: _Layout, index: int, *, selecting: bool) -> int:
    # The (index+1)th leaf starts one right subtree. Its height is the
    # number of trailing zeroes in the leaf number.
    leaves = index + 1
    height = layout.selector if selecting else layout.groups.bit_length() - 1
    forks = leaves + height - leaves.bit_count() - ((leaves & -leaves).bit_length() - 1)
    if selecting:
        return (
            layout.select_start
            + 3 * forks
            - 1
            + 3 * leaves
            + leaves * (leaves - 1) // 2
        )
    return layout.prefix_start + 3 * forks + ((1 << layout.selector) + 1) * leaves


def _stride_digits(start: int, stride: int, count: int) -> int:
    """Decimal widths in an arithmetic progression, counted at powers of ten."""
    result, cut = count, 10
    while cut <= start + stride * (count - 1):
        result += count - max(0, (cut - start + stride - 1) // stride)
        cut *= 10
    return result


def bank_price(n: int) -> int:
    """The shorter full bank of the two pairs of widths that race from ten inputs."""
    return min(_full_price(_layout(n, widths)) for widths in _raced(n))


def _raced(n: int) -> set[tuple[int, int]]:
    return {bank_widths(n), bank_bits(n)} if n > 9 else {bank_widths(n)}


def _full_price(layout: _Layout) -> int:
    """Price every suffix word with equally many references to each top entry."""
    q, groups = 1 << layout.selector, layout.groups
    # Replace the three symbolic goto operands in the fixed output block.
    total = sum(len(line) + 1 for line in _output_lines() if not line.startswith("@"))
    total += (
        _digits(layout.select_start)
        - len("@selector")
        + 2 * (_digits(layout.end) - len("@done"))
    )
    total += len("if 255 increment")  # final line has no newline
    total += 40 * (q + groups - 2) - 17
    total += ordered_address_digits(
        q - 1, partial(_right_target, layout, selecting=True)
    )
    total += ordered_address_digits(
        groups - 1, partial(_right_target, layout, selecting=False)
    )
    total += q * (44 + _digits(layout.prefix_start)) + 15 * q * (q - 1) // 2
    total += 17 * groups + 11 * q * groups
    # A rank of two digits: in each top word, each group and the selector's leaves.
    wide = max(0, q - 10)
    total += wide * ((1 << (1 << layout.suffix)) + groups) + wide * (wide + 1) // 2

    start, child_digits = 56, _digits(2) + _digits(53)
    for height in range(1, layout.suffix + 1):
        halves = 1 << (1 << (height - 1))
        words = halves**2
        reads = 11 * q if height == layout.suffix else 28
        total += (24 + reads) * words + 2 * halves * child_digits
        stride = q + 2 if height == layout.suffix else 4
        child_digits = _stride_digits(start, stride, words)
        start += stride * words
    alphabet = 1 << (1 << layout.suffix)
    return total + (q * groups // alphabet) * child_digits


def scaling_terms(n: int, _: str) -> dict[str, int]:
    """Return the full bank price from eight inputs."""
    return {"F": bank_price(n) if n >= 8 else 0}


def execution_terms(n: int, _: str) -> dict[str, int]:
    """The longest bank path reads all ones and prints zero."""
    selector, suffix = bank_widths(n) if n >= 8 else (0, 0)
    return {"E": max(4 * n + 49, 3 * n + suffix + 3 * (1 << selector) + 53)}


def workspace_terms(n: int, _: str) -> dict[str, int]:
    """Price the longest cursor and the three ASCII cells on the zero tail."""
    if n < 8:
        return {"V": 0}
    end = max(_layout(n, widths).end for widths in _raced(n))
    return {"V": 20 + end.bit_length() + n.bit_length()}
