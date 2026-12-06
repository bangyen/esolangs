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
    assert_analysis_complement("Tubes", "subtree_ids", "01")
    _check_spatial_tree()


def _check_spatial_tree() -> None:
    from random import Random

    from esolangs.languages.tubes.generator import _spatial_tree
    from esolangs.languages.tubes.interpreter import run
    from esolangs.runtime.io import ScriptedIO

    n = 6
    table = f"{Random(1847).getrandbits(1 << n):0{1 << n}b}"
    source = _spatial_tree(table, n)
    for row, bit in enumerate(table):
        stdin = esolangs.encode_inputs("Tubes", list(map(int, f"{row:0{n}b}")))
        io = ScriptedIO(stdin)
        run(source, io)
        assert io.getvalue() == bit
