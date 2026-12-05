"""Backstroke generator: the shared-subtable router-pair route."""

from random import Random

import esolangs
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import evaluate_generated


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def test_the_diagram_shares_subtables() -> None:
    """A narrow table's router pairs ship at 613 chars, its halving 3,611."""
    table = _narrow(8)
    template = esolangs.generate("Backstroke", table)
    assert len(str(template.source)) == 613
    assert evaluate_generated("Backstroke", table) == table
    assert_analysis_complement("Backstroke", "subtree_ids", _narrow(4))

    dense = f"{Random(1847).getrandbits(128):0128b}"
    template = esolangs.generate("Backstroke", dense)
    assert isinstance(template.source, str)
    assert template.source.startswith("[(0) 1] [(0) 1 2] ")
    assert evaluate_generated("Backstroke", dense) == dense
