"""Tubes generator: the shared-subtable diagram route."""

from random import Random
from unittest.mock import patch

import esolangs
from esolangs.generation.grid import grid_area
from esolangs.generation.projection import input_weights
from esolangs.languages.tubes import generator
from tests.support.analysis_support import assert_analysis_complement
from tests.support.evaluation import _evaluate
from tests.support.generator_support import (
    evaluate_generated,
)


def _narrow(n: int) -> str:
    """Two subtables a level, (a, b) -> (a + b, a + a): every input essential."""
    a, b = "01", "11"
    for _ in range(n - 1):
        a, b = a + b, a + a
    return a


def test_the_diagram_shares_subtables() -> None:
    """A narrow table's diagram ships at 192 cells, its lookup 1,284."""
    table = _narrow(8)
    program = esolangs.generate("Tubes", table)
    assert isinstance(program, esolangs.ProgramArtifact)
    assert grid_area(str(program.source)) == 192
    assert evaluate_generated("Tubes", table) == table
    assert_analysis_complement("Tubes", "subtree_ids", "01")


def test_every_pair_encoding_reads_either_row() -> None:
    """Each of the six encodings runs every row, though only one ships."""
    table = format(Random(1847).getrandbits(128), "0128b")
    lookup = input_weights(table, 7)
    choices = generator._pairings(table)
    assert len(choices) == 6
    for choice in choices:
        with patch.object(generator, "_pairings", return_value=[choice]):
            program = generator._plane(lookup, 8, paired=True)
        assert program is not None
        assert _evaluate("Tubes", program, inputs=7) == table
    assert generator._plane(input_weights("0011" * 32, 7), 8, paired=True) is None
