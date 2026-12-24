"""ZTOALC L's weighted sums: sizes and every row."""

from collections.abc import Callable
from unittest.mock import patch

import pytest

import esolangs

#: Tables of two halves a and b of n inputs.
_RULES: dict[str, Callable[[int, int, int], bool]] = {
    "majority": lambda a, b, n: a.bit_count() + b.bit_count() > n // 2,
    "a < b": lambda a, b, _n: a < b,
    "a == b": lambda a, b, _n: a == b,
    "carry": lambda a, b, n: a + b >= 1 << n // 2,
}


def _table(name: str, n: int) -> str:
    half = n // 2
    return "".join(
        "01"[_RULES[name](row >> half, row & (1 << half) - 1, n)]
        for row in range(1 << n)
    )


@pytest.mark.parametrize("name", _RULES)
def test_a_sum_answers_every_row(name: str) -> None:
    table = _table(name, 6)
    artifact = esolangs.generate("ZTOALC L", table)
    for row in range(64):
        bits = [row >> (5 - j) & 1 for j in range(6)]
        assert artifact.evaluate(bits).answer == table[row]


def test_a_cell_a_sum() -> None:
    """Twelve inputs have 13 counts, and a < b 127 differences, not 4,096 rows.

    A walk now answers a < b smaller, so its sum is drawn with no walk to race.
    """
    sizes = {name: _table(name, 12) for name in ("majority", "a < b")}
    with patch("esolangs.languages.ztoalc_l.generator.machine", return_value=None):
        found = {
            name: len(esolangs.generate("ZTOALC L", table).source)
            for name, table in sizes.items()
        }
    assert found == {"majority": 513, "a < b": 2650}
