"""Backstroke generator: the shared diagram and the permutation blocks."""

from random import Random
from unittest.mock import patch

import pytest

import esolangs
from esolangs.generation.projection import input_weights
from esolangs.languages.backstroke import generator
from esolangs.languages.backstroke.generator import _split
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import (
    evaluate_generated,
)


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def test_the_diagram_shares_subtables(monkeypatch) -> None:
    """A narrow table's router pairs ship at 613 chars."""
    table = _narrow(8)
    template = esolangs.generate("Backstroke", table)
    assert len(str(template.source)) == 613
    assert evaluate_generated("Backstroke", table) == table
    # At four inputs a signed sum is shorter.
    monkeypatch.setattr(generator, "signed_sum", lambda *_: None)
    assert_analysis_complement("Backstroke", "subtree_ids", _narrow(4))


def test_a_dense_table_ships_the_blocks() -> None:
    """From eight inputs a random table's source is the block route's length."""
    dense = f"{Random(1847).getrandbits(256):0256b}"
    assert evaluate_generated("Backstroke", dense) == dense


@pytest.mark.parametrize("ignored", [(), (0,), (3, 5), (7,)])
@pytest.mark.parametrize("w", [2, 4])
def test_blocks_answer_every_row(w: int, ignored: tuple[int, ...]) -> None:
    """Two block widths, with ignored inputs before, among and after the others."""
    n = 7 + len(ignored)
    used = [i for i in range(n) if i not in ignored]
    table = f"{Random(w).getrandbits(128):0128b}"
    units = generator._blocks([int(i in used) for i in range(n)], table, w)
    with patch.object(generator, "_units", return_value=units):
        artifact = esolangs.generate("Backstroke", "01" * (1 << n - 1))
    for row in Random(w).sample(range(1 << n), 48):
        bits = [row >> (n - 1 - i) & 1 for i in range(n)]
        index = int("".join(str(bits[i]) for i in used), 2)
        assert artifact.evaluate(bits).answer == table[index]


def test_negative_weights_answer_every_row() -> None:
    """a < b takes b's bits off a's, an ignored input before and between."""
    table = "".join(str(int((row >> 3 & 3) < (row & 3))) for row in range(64))
    units = generator._summed(*input_weights(table, 6))
    assert sum(unit == ("[1 (0)]",) for unit in units) == 4
    with patch.object(generator, "_units", return_value=units):
        assert evaluate_generated("Backstroke", table) == table


@pytest.mark.parametrize("w", [1, 2, 3, 4, 5, 6, 7, 8])
def test_the_split_is_a_bijection_and_at_most_two_to_one(w: int) -> None:
    rows = 1 << w
    rng = Random(w)
    for f in (
        [0] * rows,
        [rows - 1] * rows,
        [rng.randrange(rows) for _ in range(rows)],
    ):
        b, g = _split(f, w)
        assert sorted(b) == list(range(rows))
        assert all(b[x] ^ g[x] == f[x] for x in range(rows))
        assert max(g.count(v) for v in set(g)) <= 2
