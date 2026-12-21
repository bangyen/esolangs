"""Backstroke generator: the shared diagram and the permutation blocks."""

from random import Random

import pytest

import esolangs
from esolangs.languages.backstroke.generator import _block_route, _split, _text_length
from esolangs.languages.backstroke.proof_formulas import _blocks
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import evaluate_generated


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def test_the_diagram_shares_subtables() -> None:
    """A narrow table's router pairs ship at 613 chars."""
    table = _narrow(8)
    template = esolangs.generate("Backstroke", table)
    assert len(str(template.source)) == 613
    assert evaluate_generated("Backstroke", table) == table
    assert_analysis_complement("Backstroke", "subtree_ids", _narrow(4))


def test_a_dense_table_ships_the_blocks() -> None:
    """From eight inputs a random table's source is the block route's length."""
    dense = f"{Random(1847).getrandbits(256):0256b}"
    template = esolangs.generate("Backstroke", dense)
    assert len(str(template.source)) == _blocks(8)
    assert evaluate_generated("Backstroke", dense) == dense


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


@pytest.mark.medium
def test_reading_fewer_inputs_never_lengthens_the_blocks() -> None:
    """The size bound's premise for tables that ignore inputs."""
    for n in range(2, 23):
        for m in range(1, n):
            for used in (list(range(m)), list(range(n - m, n))):
                lengths = []
                w = 1
                while w + w.bit_length() - 1 <= m:
                    lengths.append(_text_length(_block_route("", n, used, w)))
                    w *= 2
                assert min(lengths) <= _blocks(n), (n, m)
