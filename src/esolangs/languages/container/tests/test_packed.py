"""Signed-difference maxima and simultaneous admission by the default race."""

import pytest

from esolangs.languages.container.generator import (
    _packed_program,
    _threshold_program,
    block_bits,
    container,
)
from esolangs.languages.container.interpreter import _Machine
from esolangs.languages.container.tests.resource_witnesses import resource_tables
from esolangs.languages.container.tests.source_size import packed_max
from tests.support.event_io import ReadFirstIO, count_steps


def test_five_input_source_maximum() -> None:
    # Keep the largest threshold price per final two-bit word and packed price.
    weights = [16, 8, 4, 2, 1]
    fixed = len(_packed_program(5, weights, 1, iter([0]))) - 1
    base = len(_threshold_program(5, weights, "0" * 32))
    states: dict[tuple[int, int], int] = {}
    for h in range(16):
        following: dict[tuple[int, int], int] = {}
        for word in range(4):
            first, last = divmod(word, 2)
            inside = (6 + len(str(2 * h + 1)) + first) if first != last else 0
            if not h:
                following[word, fixed + 1] = base + inside
                continue
            for (prior, price), threshold in states.items():
                extra = len(f"\n{word - prior} b>={h}") if word != prior else 0
                boundary = (
                    6 + len(str(2 * h)) + (1 - first) if prior % 2 != first else 0
                )
                key = word, price + extra
                following[key] = max(
                    following.get(key, 0), threshold + inside + boundary
                )
        states = following
    assert max(min(price, v) for (_, price), v in states.items()) == 633
    # At most fifteen (shorter) projected changes and no wider weights.
    assert base + 15 * 9 < 633


def _letters(count: int) -> int:
    cost, width, available = 0, 1, 52
    while count > 0:
        take = min(count, available)
        cost += width * take
        count -= take
        width += 1
        available *= 52
    return cost


def test_competing_prices_at_the_finite_cutoffs() -> None:
    for n in range(19, 512):
        s = block_bits(n)
        size = 1 << s
        high = n - s
        blocks = 1 << high
        limit = (1 << size) - 1
        digits = len(str(limit))
        top = limit // 10 ** (digits - 1)
        nodes = blocks - 1 + 3 * (blocks - 2 * (top + 1) - 2)
        tree = 2 * nodes + 4 * _letters(nodes) + 2 * _letters(blocks - 3)
        threshold = sum(
            j * (1 << (j - 1)) * (6 + len(str(size << j))) for j in range(1, high)
        )
        cap = packed_max(n) if n < 32 else blocks * (digits + 7 + len(str(blocks)))
        assert min(tree, threshold) >= cap


@pytest.mark.medium
@pytest.mark.parametrize("n", [5, 6, 7, 8, 10, 14])
def test_selected_witness_executes(n: int) -> None:
    (table,) = resource_tables(n)
    program = container(table)
    assert len(program) == (633 if n == 5 else packed_max(n))
    ticks = 2 * n + 2 if n == 5 else 2 * n + 2 * (1 << block_bits(n)) + 2
    for row in (0, table.index("1"), len(table) - 1):
        io = ReadFirstIO(f"{row:0{n}b}!", expected=n)
        machine = _Machine(program.splitlines(), io)
        assert count_steps(machine, ticks) == ticks
        assert io.getvalue() == table[row]
        assert io.input_char() == ord("!")


@pytest.mark.medium
@pytest.mark.parametrize("n", [9, 11, 12, 13, 15, 16, 17, 18])
def test_finite_witness_reaches_the_price(n: int) -> None:
    (table,) = resource_tables(n)
    assert len(container(table)) == packed_max(n)
