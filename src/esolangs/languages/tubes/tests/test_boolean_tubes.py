"""Tubes generator: the shared-subtable diagram route."""

import esolangs
from esolangs.generation.grid import grid_area
from tests.support.analysis_support import assert_analysis_complement
from tests.support.generator_support import evaluate_generated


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


def test_the_diagram_reads_the_analysis() -> None:
    assert_analysis_complement("Tubes", "subtree_ids", "01")
