"""Price the cyclic witness without constructing its truth table."""

from collections import Counter
from itertools import pairwise

import pytest

from esolangs.languages.bruijndejx.generator import _FIRST, _REST, bruijndejx
from esolangs.languages.bruijndejx.proof_formulas import size_terms
from esolangs.languages.bruijndejx.tests.resource_witnesses import resource_tables


def _widths(start: int, count: int) -> dict[int, int]:
    widths = {}
    width = 1
    end = capacity = len(_FIRST)
    while count:
        used = min(count, max(0, end - start))
        if used:
            widths[width] = used
            count -= used
            start += used
        width += 1
        capacity *= len(_REST)
        end += capacity
    return widths


def _witness_size(n: int) -> int:
    height = 1
    while 1 << (height + 1) <= n - height - 3:
        height += 1
    size = 46  # Both headers and all six leaf occurrences.
    issued = 0
    inline_sum = 6  # Both leaves.
    for level in range(1, height + 1):
        children = 1 << (1 << (level - 1))
        count = children**2
        inline_sum = 2 * count + (2 * children - 1) * inline_sum
        widths = _widths(issued, count)
        issued += count
        spelling = sum(width * names for width, names in widths.items())
        size += 4 * count + spelling  # Operator, declaration and its name.
        if level < height:
            # All ordered pairs occur. An equal pair references its child once.
            size += (spelling + count) * (2 * count - 1)

    # The first cycle introduces every mask in order and references it twice.
    size += 2 * (spelling + count)
    prices: Counter[int] = Counter()
    for width, names in widths.items():
        prices[width + 1] += names  # Equal pairs.
        for other, group in widths.items():
            prices[width + other + 2] += names * (group - (width == other))
        prices[2 * width + 2] -= names - 1  # Neighbors within the cycle.
    for first, last in pairwise([*widths, next(iter(widths))]):
        prices[first + last + 2] -= 1
    parents = 1 << (n - height - 2)
    remaining = parents - count
    for price, pairs in sorted(prices.items(), reverse=True):
        take = min(remaining, pairs)
        size += take * price
        remaining -= take
    assert remaining == 0

    # The outer cycle references each distinct named parent twice. Above
    # them are 2*parents-1 unique unfolded bodies, all with two-char operators.
    size += sum((3 * w + 4) * group for w, group in _widths(issued, parents).items())
    size += 2 * (3 * parents - 1)
    # Each parent occurs twice inline, and at most count pairs are equal.
    # Sorting both use counts and mask costs gives at least their mean
    # product. Include the operators in these parents and all bodies above.
    assert (
        2 * (2 * parents - count) * inline_sum + (8 * parents - 2) * count
        >= size * count
    )
    return size


@pytest.mark.medium
def test_shared_witness_through_128_row_masks() -> None:
    for n in range(13, 139):
        witness = _witness_size(n)
        if n <= 19:
            (table,) = resource_tables(n)
            assert len(bruijndejx(table)) == witness
        assert size_terms(n, "")["S"] == witness, n
